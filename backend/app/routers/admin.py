from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import require_roles
from app.db import get_db
from app.models.schemas import (
    AdminRoleUpdate,
    AdminStatusUpdate,
    AuditLogEntry,
    UserProfile,
)

router = APIRouter(prefix="/api/admin", tags=["Administration & RBAC"])


@router.get("/users", response_model=list[UserProfile])
def admin_list_users(admin: UserProfile = Depends(require_roles("admin"))):
    db = get_db()
    users = db.list_users()
    return [
        UserProfile(
            id=u["id"],
            email=u["email"],
            full_name=u["full_name"],
            role=u["role"],
            is_demo=u["is_demo"],
            is_active=u["is_active"],
            email_verified=u["email_verified"],
            totp_enabled=u["totp_enabled"],
            dashboard_preferences=u.get("dashboard_preferences", {}),
            auth_mode="demo_sandbox" if u["is_demo"] else "local_secure",
            created_at=u["created_at"],
        )
        for u in users
    ]


@router.patch("/users/{user_id}/role", response_model=UserProfile)
def admin_update_role(
    user_id: str,
    payload: AdminRoleUpdate,
    request: Request,
    admin: UserProfile = Depends(require_roles("admin")),
):
    db = get_db()
    target = db.get_user_by_id(user_id)
    if not target or target["is_demo"]:
        raise HTTPException(status_code=404, detail="Registered user not found.")
    if user_id == admin.id and payload.role != "admin":
        raise HTTPException(status_code=400, detail="Administrators cannot demote their own active account.")
    updated = db.update_user_role(user_id, payload.role)
    db.log_audit_event(
        event_type="role_changed",
        actor_user_id=admin.id,
        actor_email=admin.email,
        target_resource=f"user:{user_id}",
        outcome="success",
        ip_address=request.client.host if request.client else "unknown",
        details={"old_role": target["role"], "new_role": payload.role},
    )
    return UserProfile(
        id=updated["id"],
        email=updated["email"],
        full_name=updated["full_name"],
        role=updated["role"],
        is_demo=False,
        is_active=updated["is_active"],
        email_verified=updated["email_verified"],
        totp_enabled=updated["totp_enabled"],
        dashboard_preferences=updated.get("dashboard_preferences", {}),
        auth_mode="local_secure",
        created_at=updated["created_at"],
    )


@router.patch("/users/{user_id}/status", response_model=UserProfile)
def admin_update_status(
    user_id: str,
    payload: AdminStatusUpdate,
    request: Request,
    admin: UserProfile = Depends(require_roles("admin")),
):
    db = get_db()
    target = db.get_user_by_id(user_id)
    if not target or target["is_demo"]:
        raise HTTPException(status_code=404, detail="Registered user not found.")
    if user_id == admin.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own active account.")
    updated = db.update_user_status(user_id, payload.is_active)
    db.log_audit_event(
        event_type="user_status_changed",
        actor_user_id=admin.id,
        actor_email=admin.email,
        target_resource=f"user:{user_id}",
        outcome="success",
        ip_address=request.client.host if request.client else "unknown",
        details={"is_active": payload.is_active},
    )
    return UserProfile(
        id=updated["id"],
        email=updated["email"],
        full_name=updated["full_name"],
        role=updated["role"],
        is_demo=False,
        is_active=updated["is_active"],
        email_verified=updated["email_verified"],
        totp_enabled=updated["totp_enabled"],
        dashboard_preferences=updated.get("dashboard_preferences", {}),
        auth_mode="local_secure",
        created_at=updated["created_at"],
    )


@router.get("/audit-logs", response_model=list[AuditLogEntry])
def admin_audit_logs(
    limit: int = 100,
    admin: UserProfile = Depends(require_roles("admin")),
):
    return get_db().list_audit_logs(user_id=None, limit=limit)
