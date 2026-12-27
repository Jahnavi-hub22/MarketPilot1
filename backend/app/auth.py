from __future__ import annotations

import base64
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import io
import secrets
import smtplib
from email.message import EmailMessage
import time
from typing import Any, Optional
import uuid

import jwt
import pyotp
import qrcode
import qrcode.image.svg
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings
from app.db import get_db, verify_password
from app.models.schemas import (
    AuthTokenResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    TwoFactorDisableRequest,
    TwoFactorLoginChallenge,
    TwoFactorVerifySetupRequest,
    UserLogin,
    UserProfile,
    UserRegister,
    UserRole,
)

security = HTTPBearer(auto_error=False)

# In-memory sliding window rate limiter: key -> list[attempt_timestamps]
_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)


def clear_rate_limits() -> None:
    """Test helper to reset in-memory login rate limits."""
    _LOGIN_ATTEMPTS.clear()


def _get_client_ip(request: Optional[Request]) -> str:
    if not request:
        return "unknown"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_and_record_login_rate_limit(email: str, ip: str, failed: bool = False) -> None:
    settings = get_settings()
    now = time.time()
    window = settings.login_rate_limit_window_seconds
    max_attempts = settings.login_rate_limit_max_attempts
    keys = [f"email:{email.lower().strip()}", f"ip:{ip}"]

    for key in keys:
        _LOGIN_ATTEMPTS[key] = [t for t in _LOGIN_ATTEMPTS[key] if now - t < window]
        if len(_LOGIN_ATTEMPTS[key]) >= max_attempts:
            get_db().log_audit_event(
                event_type="login_rate_limited",
                actor_email=email.lower().strip(),
                outcome="blocked",
                ip_address=ip,
                details={"window_seconds": window, "max_attempts": max_attempts},
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many failed login attempts. Please retry after {window // 60} minute(s).",
                headers={"Retry-After": str(window)},
            )
    if failed:
        for key in keys:
            _LOGIN_ATTEMPTS[key].append(now)


def _clear_login_failures(email: str, ip: str) -> None:
    _LOGIN_ATTEMPTS.pop(f"email:{email.lower().strip()}", None)
    _LOGIN_ATTEMPTS.pop(f"ip:{ip}", None)


def _send_email_if_configured(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    if not settings.smtp_configured:
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from_email
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=8) as server:
            if settings.smtp_user and settings.smtp_password:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return True
    except Exception:
        return False


def _user_dict_to_profile(user: dict[str, Any], auth_mode: str = "local_secure") -> UserProfile:
    if user.get("is_demo"):
        auth_mode = "demo_sandbox"
    return UserProfile(
        id=user["id"],
        email=user["email"],
        full_name=user.get("full_name", ""),
        role=user.get("role", "viewer"),
        is_demo=bool(user.get("is_demo", False)),
        is_active=bool(user.get("is_active", True)),
        email_verified=bool(user.get("email_verified", False)),
        totp_enabled=bool(user.get("totp_enabled", False)),
        dashboard_preferences=user.get("dashboard_preferences", {}),
        auth_mode=auth_mode,  # type: ignore[arg-type]
        created_at=user["created_at"],
    )


def _issue_session_token(
    user: dict[str, Any],
    remember_me: bool = False,
    ip_address: str = "unknown",
    user_agent: str = "unknown",
) -> tuple[str, str]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    delta = timedelta(days=settings.remember_session_days) if remember_me else timedelta(hours=settings.session_ttl_hours)
    exp = now + delta
    jti = str(uuid.uuid4())
    payload = {
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"],
        "jti": jti,
        "typ": "session",
        "exp": exp,
        "iat": now,
    }
    token = jwt.encode(payload, settings.local_auth_secret, algorithm="HS256")
    get_db().create_session(
        user_id=user["id"],
        jti=jti,
        remember_me=remember_me,
        expires_at=exp.isoformat(),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return token, exp.isoformat()


def _issue_mfa_challenge_token(user_id: str, remember_me: bool) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "typ": "mfa_challenge",
        "remember_me": remember_me,
        "exp": now + timedelta(minutes=5),
        "iat": now,
    }
    return jwt.encode(payload, settings.local_auth_secret, algorithm="HS256")


def _try_supabase_client():
    settings = get_settings()
    if not settings.supabase_configured:
        return None
    try:
        from supabase import create_client

        return create_client(settings.supabase_url, settings.supabase_anon_key)
    except Exception:
        return None


def register_user(req: UserRegister, request: Optional[Request] = None) -> AuthTokenResponse:
    settings = get_settings()
    db = get_db()
    ip = _get_client_ip(request)

    if db.get_user_by_email(req.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Privilege escalation guard: registration only permits 'viewer' or 'analyst'
    role = req.account_type if req.account_type in ("viewer", "analyst") else "viewer"

    sb = _try_supabase_client()
    if sb is not None:
        try:
            sb.auth.sign_up(
                {
                    "email": req.email,
                    "password": req.password,
                    "options": {"data": {"full_name": req.full_name, "role": role}},
                }
            )
        except Exception:
            pass

    user = db.create_user(
        email=req.email,
        password=req.password,
        full_name=req.full_name,
        role=role,
        email_verified=False,
    )
    raw_token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    db.create_email_verification_token(user["id"], raw_token, expires_at)

    verify_link = f"{settings.app_public_url}?verify_token={raw_token}"
    sent = _send_email_if_configured(
        user["email"],
        "Verify your MarketPilot account",
        f"Hello {user['full_name']},\n\nPlease verify your MarketPilot email using this token or link:\nToken: {raw_token}\nLink: {verify_link}\n\nThis token expires in 24 hours.",
    )

    db.log_audit_event(
        event_type="user_registered",
        actor_user_id=user["id"],
        actor_email=user["email"],
        target_resource=f"user:{user['id']}",
        outcome="success",
        ip_address=ip,
        details={"role": role, "email_dispatched": sent},
    )

    return AuthTokenResponse(
        email_verification_required=True,
        dev_verification_token=raw_token if (settings.is_development and not sent) else None,
        message=(
            "Account created. Please check your email to verify your address before signing in."
            if sent
            else "Account created. Verify your email using the verification token below (Development Mode — SMTP not configured)."
        ),
        user=_user_dict_to_profile(user),
    )


def verify_email_token(raw_token: str, request: Optional[Request] = None) -> dict[str, Any]:
    db = get_db()
    ip = _get_client_ip(request)
    user_id = db.consume_email_verification_token(raw_token.strip())
    if not user_id:
        db.log_audit_event(
            event_type="email_verification_failed",
            outcome="failure",
            ip_address=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token is invalid or has expired.",
        )
    user = db.get_user_by_id(user_id)
    db.log_audit_event(
        event_type="email_verified",
        actor_user_id=user_id,
        actor_email=user["email"] if user else None,
        outcome="success",
        ip_address=ip,
    )
    return {"verified": True, "email": user["email"] if user else ""}


def resend_verification(email: str, request: Optional[Request] = None) -> dict[str, Any]:
    settings = get_settings()
    db = get_db()
    user = db.get_user_by_email(email)
    if not user or user.get("is_demo"):
        return {"message": "If an unverified account exists for that email, a verification token has been issued."}
    if user.get("email_verified"):
        return {"message": "This email address is already verified."}
    raw_token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    db.create_email_verification_token(user["id"], raw_token, expires_at)
    sent = _send_email_if_configured(
        user["email"],
        "Verify your MarketPilot account",
        f"Your MarketPilot email verification token: {raw_token}",
    )
    return {
        "message": "Verification token generated.",
        "dev_verification_token": raw_token if (settings.is_development and not sent) else None,
    }


def login_user(req: UserLogin, request: Optional[Request] = None) -> AuthTokenResponse:
    db = get_db()
    ip = _get_client_ip(request)
    ua = request.headers.get("user-agent", "unknown") if request else "unknown"
    email_clean = req.email.strip().lower()

    _check_and_record_login_rate_limit(email_clean, ip, failed=False)

    user = db.get_user_by_email(email_clean)
    if not user or user.get("is_demo") or not verify_password(req.password, user["password_hash"]):
        _check_and_record_login_rate_limit(email_clean, ip, failed=True)
        db.log_audit_event(
            event_type="login_failed",
            actor_email=email_clean,
            outcome="failure",
            ip_address=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.get("is_active", True):
        db.log_audit_event(
            event_type="login_blocked_disabled",
            actor_user_id=user["id"],
            actor_email=user["email"],
            outcome="blocked",
            ip_address=ip,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    if not user.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before signing in.",
        )

    _clear_login_failures(email_clean, ip)

    if user.get("totp_enabled"):
        challenge = _issue_mfa_challenge_token(user["id"], req.remember_me)
        db.log_audit_event(
            event_type="login_2fa_challenge_issued",
            actor_user_id=user["id"],
            actor_email=user["email"],
            outcome="pending_2fa",
            ip_address=ip,
        )
        return AuthTokenResponse(
            requires_2fa=True,
            challenge_token=challenge,
            message="Two-factor authentication code required.",
        )

    token, exp_iso = _issue_session_token(user, remember_me=req.remember_me, ip_address=ip, user_agent=ua)
    db.log_audit_event(
        event_type="login_success",
        actor_user_id=user["id"],
        actor_email=user["email"],
        outcome="success",
        ip_address=ip,
        details={"remember_me": req.remember_me},
    )
    return AuthTokenResponse(
        access_token=token,
        expires_at=exp_iso,
        user=_user_dict_to_profile(user),
    )


def complete_2fa_login(req: TwoFactorLoginChallenge, request: Optional[Request] = None) -> AuthTokenResponse:
    settings = get_settings()
    db = get_db()
    ip = _get_client_ip(request)
    ua = request.headers.get("user-agent", "unknown") if request else "unknown"

    try:
        payload = jwt.decode(req.challenge_token, settings.local_auth_secret, algorithms=["HS256"])
        if payload.get("typ") != "mfa_challenge":
            raise ValueError("Invalid token type")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="2FA challenge expired or invalid. Please sign in again.",
        )

    user = db.get_user_by_id(payload["sub"])
    if not user or not user.get("totp_enabled") or not user.get("totp_secret"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="2FA is not active on this account.")

    code_clean = req.code.strip().replace(" ", "")
    totp = pyotp.TOTP(user["totp_secret"])
    verified = totp.verify(code_clean, valid_window=1)
    used_backup = False
    if not verified:
        used_backup = db.consume_recovery_code(user["id"], code_clean)
        verified = used_backup

    if not verified:
        db.log_audit_event(
            event_type="2fa_verification_failed",
            actor_user_id=user["id"],
            actor_email=user["email"],
            outcome="failure",
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid 2FA or backup recovery code.")

    remember = bool(payload.get("remember_me", req.remember_me))
    token, exp_iso = _issue_session_token(user, remember_me=remember, ip_address=ip, user_agent=ua)
    db.log_audit_event(
        event_type="2fa_verified_login",
        actor_user_id=user["id"],
        actor_email=user["email"],
        outcome="success",
        ip_address=ip,
        details={"used_backup_code": used_backup},
    )
    return AuthTokenResponse(
        access_token=token,
        expires_at=exp_iso,
        user=_user_dict_to_profile(user),
    )


def request_password_reset(req: ForgotPasswordRequest, request: Optional[Request] = None) -> dict[str, Any]:
    settings = get_settings()
    db = get_db()
    ip = _get_client_ip(request)
    user = db.get_user_by_email(req.email)
    dev_token = None

    if user and not user.get("is_demo"):
        raw_token = secrets.token_urlsafe(32)
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        db.create_password_reset_token(user["id"], raw_token, expires_at)
        sent = _send_email_if_configured(
            user["email"],
            "MarketPilot Password Reset",
            f"Reset token (valid 30 minutes): {raw_token}",
        )
        if settings.is_development and not sent:
            dev_token = raw_token
        db.log_audit_event(
            event_type="password_reset_requested",
            actor_user_id=user["id"],
            actor_email=user["email"],
            outcome="success",
            ip_address=ip,
        )

    return {
        "message": "If an account exists for that email, password reset instructions have been issued.",
        "dev_reset_token": dev_token,
    }


def reset_password_with_token(req: ResetPasswordRequest, request: Optional[Request] = None) -> dict[str, Any]:
    db = get_db()
    ip = _get_client_ip(request)
    user_id = db.consume_password_reset_token(req.token.strip())
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token is invalid or has expired.",
        )
    user = db.get_user_by_id(user_id)
    db.update_user_password(user_id, req.new_password)
    db.revoke_all_user_sessions(user_id)
    db.log_audit_event(
        event_type="password_reset_completed",
        actor_user_id=user_id,
        actor_email=user["email"] if user else None,
        outcome="success",
        ip_address=ip,
    )
    return {"status": "password_reset", "message": "Password updated and existing sessions revoked."}


def change_password(user: UserProfile, req: ChangePasswordRequest, request: Optional[Request] = None) -> dict[str, Any]:
    if user.is_demo:
        raise HTTPException(status_code=403, detail="Demo sandbox identity cannot change passwords.")
    db = get_db()
    raw_user = db.get_user_by_id(user.id)
    if not raw_user or not verify_password(req.current_password, raw_user["password_hash"]):
        raise HTTPException(status_code=401, detail="Current password is incorrect.")
    db.update_user_password(user.id, req.new_password)
    db.log_audit_event(
        event_type="password_changed",
        actor_user_id=user.id,
        actor_email=user.email,
        outcome="success",
        ip_address=_get_client_ip(request),
    )
    return {"status": "updated"}


def setup_totp_for_user(user: UserProfile) -> dict[str, Any]:
    if user.is_demo:
        raise HTTPException(status_code=403, detail="Demo sandbox identity cannot enroll 2FA.")
    secret = pyotp.random_base32()
    get_db().set_pending_totp(user.id, secret)
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=user.email, issuer_name="MarketPilot")
    img = qrcode.make(uri, image_factory=qrcode.image.svg.SvgPathImage)
    buf = io.BytesIO()
    img.save(buf)
    svg_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {
        "manual_secret": secret,
        "otpauth_uri": uri,
        "qr_svg_data_url": f"data:image/svg+xml;base64,{svg_b64}",
    }


def verify_and_enable_totp(user: UserProfile, req: TwoFactorVerifySetupRequest, request: Optional[Request] = None) -> dict[str, Any]:
    if user.is_demo:
        raise HTTPException(status_code=403, detail="Demo sandbox identity cannot enroll 2FA.")
    db = get_db()
    raw = db.get_user_by_id(user.id)
    pending = raw.get("totp_pending_secret") if raw else None
    if not pending:
        raise HTTPException(status_code=400, detail="No pending 2FA enrollment found. Start 2FA setup first.")
    totp = pyotp.TOTP(pending)
    if not totp.verify(req.code.strip(), valid_window=1):
        raise HTTPException(status_code=400, detail="Invalid 6-digit authenticator code.")
    recovery_codes = [
        f"MP-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
        for _ in range(8)
    ]
    db.activate_totp(user.id, pending, recovery_codes)
    db.log_audit_event(
        event_type="2fa_enrolled",
        actor_user_id=user.id,
        actor_email=user.email,
        outcome="success",
        ip_address=_get_client_ip(request),
    )
    return {
        "totp_enabled": True,
        "recovery_codes": recovery_codes,
        "message": "Save these single-use backup recovery codes in a safe place. They will not be shown again.",
    }


def disable_totp_for_user(user: UserProfile, req: TwoFactorDisableRequest, request: Optional[Request] = None) -> dict[str, Any]:
    if user.is_demo:
        raise HTTPException(status_code=403, detail="Demo sandbox identity cannot modify 2FA.")
    db = get_db()
    raw = db.get_user_by_id(user.id)
    if not raw or not verify_password(req.password, raw["password_hash"]):
        raise HTTPException(status_code=401, detail="Password verification failed.")
    if not raw.get("totp_enabled") or not raw.get("totp_secret"):
        raise HTTPException(status_code=400, detail="2FA is not currently enabled.")

    code_clean = req.code.strip().replace(" ", "")
    ok = pyotp.TOTP(raw["totp_secret"]).verify(code_clean, valid_window=1)
    if not ok:
        ok = db.consume_recovery_code(user.id, code_clean)
    if not ok:
        raise HTTPException(status_code=401, detail="Invalid 2FA or backup code.")

    db.disable_totp(user.id)
    db.log_audit_event(
        event_type="2fa_disabled",
        actor_user_id=user.id,
        actor_email=user.email,
        outcome="success",
        ip_address=_get_client_ip(request),
    )
    return {"totp_enabled": False}


def decode_token_with_jti(token: str) -> tuple[Optional[UserProfile], Optional[str]]:
    settings = get_settings()
    db = get_db()

    # 1. Local secure session JWT (validated against active session store)
    try:
        payload = jwt.decode(token, settings.local_auth_secret, algorithms=["HS256"])
        if payload.get("typ") != "session":
            return None, None
        jti = payload.get("jti")
        if not jti or not db.is_session_valid(jti):
            return None, None
        user = db.get_user_by_id(payload["sub"])
        if not user or not user.get("is_active", True) or user.get("is_demo"):
            return None, None
        return _user_dict_to_profile(user, auth_mode="local_secure"), jti
    except Exception:
        pass

    # 2. Supabase JWT fallback when configured
    if settings.supabase_configured:
        if settings.supabase_jwt_secret:
            try:
                payload = jwt.decode(
                    token,
                    settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                )
                meta = payload.get("user_metadata", {}) or {}
                role = meta.get("role", "viewer")
                if role not in ("admin", "analyst", "viewer"):
                    role = "viewer"
                return (
                    UserProfile(
                        id=payload["sub"],
                        email=payload.get("email", ""),
                        full_name=meta.get("full_name", ""),
                        role=role,
                        is_demo=False,
                        is_active=True,
                        email_verified=True,
                        totp_enabled=False,
                        auth_mode="supabase",
                        created_at=datetime.now(timezone.utc).isoformat(),
                    ),
                    None,
                )
            except Exception:
                pass
        sb = _try_supabase_client()
        if sb is not None:
            try:
                u = sb.auth.get_user(token)
                if u and u.user:
                    meta = u.user.user_metadata or {}
                    role = meta.get("role", "viewer")
                    if role not in ("admin", "analyst", "viewer"):
                        role = "viewer"
                    return (
                        UserProfile(
                            id=u.user.id,
                            email=u.user.email or "",
                            full_name=meta.get("full_name", ""),
                            role=role,
                            is_demo=False,
                            is_active=True,
                            email_verified=True,
                            totp_enabled=False,
                            auth_mode="supabase",
                            created_at=str(u.user.created_at or datetime.now(timezone.utc).isoformat()),
                        ),
                        None,
                    )
            except Exception:
                pass

    return None, None


def get_current_user_or_demo(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> UserProfile:
    """
    If a valid session token is provided, returns that authenticated user.
    If NO Authorization header is provided, returns the non-privileged Demo Sandbox Visitor.
    If an INVALID/expired/revoked token IS provided, raises 401 rather than silently downgrading.
    """
    if credentials and credentials.credentials:
        profile, _ = decode_token_with_jti(credentials.credentials)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired, revoked, or invalid. Please sign in again.",
            )
        return profile

    db = get_db()
    demo = db.get_user_by_id("demo-user-001")
    if demo:
        return _user_dict_to_profile(demo, auth_mode="demo_sandbox")
    return UserProfile(
        id="demo-user-001",
        email="demo@marketpilot.in",
        full_name="Demo Sandbox Visitor",
        role="demo",
        is_demo=True,
        is_active=True,
        email_verified=True,
        totp_enabled=False,
        auth_mode="demo_sandbox",
        created_at=datetime.now(timezone.utc).isoformat(),
    )


def get_current_user_required(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> UserProfile:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )
    profile, _ = decode_token_with_jti(credentials.credentials)
    if not profile or profile.is_demo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked authentication session.",
        )
    return profile


def get_current_session_jti(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[str]:
    if not credentials or not credentials.credentials:
        return None
    _, jti = decode_token_with_jti(credentials.credentials)
    return jti


def require_roles(*allowed_roles: UserRole, allow_demo: bool = False):
    """FastAPI dependency enforcing backend RBAC."""

    def _dependency(
        request: Request,
        user: UserProfile = Depends(get_current_user_or_demo),
    ) -> UserProfile:
        if user.is_demo and not allow_demo:
            get_db().log_audit_event(
                event_type="unauthorized_access_attempt",
                actor_user_id=user.id,
                actor_email=user.email,
                target_resource=request.url.path,
                outcome="denied_demo",
                ip_address=_get_client_ip(request),
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Please sign in with a registered account to access this workspace action.",
            )
        if user.role not in allowed_roles and not (allow_demo and user.is_demo):
            get_db().log_audit_event(
                event_type="unauthorized_access_attempt",
                actor_user_id=user.id,
                actor_email=user.email,
                target_resource=request.url.path,
                outcome="forbidden_rbac",
                ip_address=_get_client_ip(request),
                details={"user_role": user.role, "required_roles": list(allowed_roles)},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}.",
            )
        return user

    return _dependency
