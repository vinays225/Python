from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.core.security import decode_access_token
from src.database.models import User, WorkspaceMember
from src.database.session import get_db


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if not user or not user.is_active or user.deleted_at:
        raise HTTPException(status_code=303, headers={"Location": "/auth/login/"})
    return user


def api_user(request: Request, db: Session = Depends(get_db)) -> User:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    try:
        user = db.get(User, decode_access_token(auth[7:]))
    except Exception as exc:
        raise HTTPException(401, "Invalid token") from exc
    if not user or not user.is_active:
        raise HTTPException(401, "Inactive user")
    return user


def active_workspace_id(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)) -> int:
    workspace_id = request.session.get("workspace_id")
    if not workspace_id:
        membership = db.scalar(select(WorkspaceMember).where(WorkspaceMember.user_id == user.id))
        if not membership:
            raise HTTPException(403, "No workspace access")
        workspace_id = membership.workspace_id
        request.session["workspace_id"] = workspace_id
    if not user.is_super_admin and not db.scalar(select(WorkspaceMember).where(WorkspaceMember.user_id == user.id, WorkspaceMember.workspace_id == workspace_id)):
        raise HTTPException(403, "Workspace access denied")
    return int(workspace_id)


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role.value != "admin" and not user.is_super_admin:
        raise HTTPException(403, "Administrator access required")
    return user

