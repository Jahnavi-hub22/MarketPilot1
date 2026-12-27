from __future__ import annotations

from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.auth import (
    change_password,
    complete_2fa_login,
    disable_totp_for_user,
    get_current_session_jti,
    get_current_user_or_demo,
    get_current_user_required,
    login_user,
    register_user,
    request_password_reset,
    resend_verification,
    reset_password_with_token,
    setup_totp_for_user,
    verify_and_enable_totp,
    verify_email_token,
)
from app.db import get_db
from app.models.schemas import (
    AuditLogEntry,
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
    UserSessionView,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication & Account Security"])


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    dashboard_preferences: dict[str, Any] = {}


class ResendVerificationRequest(BaseModel):
    email: str


@router.post("/register", response_model=AuthTokenResponse)
def register(payload: UserRegister, request: Request):
    return register_user(payload, request=request)


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, request: Request):
    return verify_email_token(payload.token, request=request)


@router.post("/resend-verification")
def resend_email_verification(payload: ResendVerificationRequest, request: Request):
    return resend_verification(payload.email, request=request)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: UserLogin, request: Request):
    return login_user(payload, request=request)


@router.post("/login/2fa", response_model=AuthTokenResponse)
def login_2fa(payload: TwoFactorLoginChallenge, request: Request):
    return complete_2fa_login(payload, request=request)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request):
    return request_password_reset(payload, request=request)


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, request: Request):
    return reset_password_with_token(payload, request=request)


@router.get("/me", response_model=UserProfile)
def me(user: UserProfile = Depends(get_current_user_or_demo)):
    return user


@router.put("/profile", response_model=UserProfile)
def update_profile(
    payload: ProfileUpdateRequest,
    user: UserProfile = Depends(get_current_user_required),
):
    updated = get_db().update_user_profile_fields(user.id, payload.full_name, payload.dashboard_preferences)
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return UserProfile(
        id=updated["id"],
        email=updated["email"],
        full_name=updated["full_name"],
        role=updated["role"],
        is_demo=False,
        is_active=updated["is_active"],
        email_verified=updated["email_verified"],
        totp_enabled=updated["totp_enabled"],
        dashboard_preferences=updated["dashboard_preferences"],
        auth_mode=user.auth_mode,
        created_at=updated["created_at"],
    )


@router.post("/change-password")
def change_user_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: UserProfile = Depends(get_current_user_required),
):
    return change_password(user, payload, request=request)


@router.post("/logout")
def logout(
    request: Request,
    user: UserProfile = Depends(get_current_user_or_demo),
    jti: Optional[str] = Depends(get_current_session_jti),
):
    db = get_db()
    if jti:
        db.revoke_session_by_jti(jti)
    if not user.is_demo:
        db.log_audit_event(
            event_type="logout",
            actor_user_id=user.id,
            actor_email=user.email,
            outcome="success",
            ip_address=request.client.host if request.client else "unknown",
        )
    return {"status": "signed_out"}


@router.get("/sessions", response_model=list[UserSessionView])
def list_my_sessions(
    user: UserProfile = Depends(get_current_user_required),
    current_jti: Optional[str] = Depends(get_current_session_jti),
):
    rows = get_db().list_user_sessions(user.id)
    return [
        UserSessionView(
            id=r["id"],
            remember_me=r["remember_me"],
            ip_address=r["ip_address"],
            user_agent=r["user_agent"],
            created_at=r["created_at"],
            expires_at=r["expires_at"],
            is_current=(r["jti"] == current_jti),
        )
        for r in rows
    ]


@router.delete("/sessions/{session_id}")
def revoke_my_session(
    session_id: str,
    user: UserProfile = Depends(get_current_user_required),
):
    ok = get_db().revoke_session_by_id(user.id, session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Session not found.")
    get_db().log_audit_event(
        event_type="session_revoked",
        actor_user_id=user.id,
        actor_email=user.email,
        target_resource=f"session:{session_id}",
        outcome="success",
    )
    return {"revoked": session_id}


@router.post("/2fa/setup")
def totp_setup(user: UserProfile = Depends(get_current_user_required)):
    return setup_totp_for_user(user)


@router.post("/2fa/verify-setup")
def totp_verify_setup(
    payload: TwoFactorVerifySetupRequest,
    request: Request,
    user: UserProfile = Depends(get_current_user_required),
):
    return verify_and_enable_totp(user, payload, request=request)


@router.post("/2fa/disable")
def totp_disable(
    payload: TwoFactorDisableRequest,
    request: Request,
    user: UserProfile = Depends(get_current_user_required),
):
    return disable_totp_for_user(user, payload, request=request)


@router.get("/2fa/status")
def totp_status(user: UserProfile = Depends(get_current_user_required)):
    db = get_db()
    return {
        "totp_enabled": user.totp_enabled,
        "unused_recovery_codes": db.count_unused_recovery_codes(user.id) if user.totp_enabled else 0,
    }


@router.get("/activity", response_model=list[AuditLogEntry])
def my_activity_history(
    limit: int = 30,
    user: UserProfile = Depends(get_current_user_required),
):
    return get_db().list_audit_logs(user_id=user.id, limit=limit)
