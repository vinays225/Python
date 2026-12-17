import hashlib
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.authentication.dependencies import admin_user, current_user
from src.authentication.repositories import by_email
from src.authentication.schemas import LoginRequest, TokenResponse
from src.authentication.services import authenticate, register_user, validate_password
from src.core.csrf import validate_csrf
from src.core.email import send_email
from src.core.security import create_access_token, hash_password, random_token, verify_password
from src.core.templates import templates
from src.database.models import PasswordResetToken, Role, User, Workspace, WorkspaceMember
from src.database.session import get_db

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.get("/login/")
def login_page(request: Request):
    return templates.TemplateResponse(request, "auth/login.html", {})


@router.post("/login/")
def login(request: Request, email: str = Form(), password: str = Form(), csrf: str = Form(), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    try:
        user = authenticate(db, email, password, request.client.host if request.client else "unknown")
    except PermissionError as exc:
        return templates.TemplateResponse(request, "auth/login.html", {"error": str(exc)}, status_code=429)
    if not user:
        return templates.TemplateResponse(request, "auth/login.html", {"error": "Invalid email or password"}, status_code=400)
    request.session["user_id"] = user.id
    membership = db.scalar(select(WorkspaceMember).where(WorkspaceMember.user_id == user.id))
    if membership:
        request.session["workspace_id"] = membership.workspace_id
    return RedirectResponse("/dashboard", 303)


@router.get("/register/")
def register_page(request: Request):
    return templates.TemplateResponse(request, "auth/register.html", {})


@router.post("/register/")
def register(request: Request, email: str = Form(), display_name: str = Form(), password: str = Form(), csrf: str = Form(), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    try:
        user = register_user(db, email, display_name, password)
        workspace = Workspace(name=f"{display_name}'s Workspace", slug=f"ws-{user.id}")
        db.add(workspace); db.flush(); db.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id, is_admin=True)); db.commit()
    except ValueError as exc:
        return templates.TemplateResponse(request, "auth/register.html", {"error": str(exc)}, status_code=400)
    request.session.update({"user_id": user.id, "workspace_id": workspace.id})
    return RedirectResponse("/dashboard", 303)


@router.post("/logout/")
def logout(request: Request, csrf: str = Form()):
    validate_csrf(request, csrf); request.session.clear()
    return RedirectResponse("/auth/login/", 303)


@router.get("/change-password/")
def change_password_page(request: Request, user: User = Depends(current_user)):
    return templates.TemplateResponse(request, "auth/change_password.html", {"user": user})


@router.post("/change-password/")
def change_password(request: Request, current_password: str = Form(), new_password: str = Form(), csrf: str = Form(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    if not verify_password(current_password, user.password_hash):
        return templates.TemplateResponse(request, "auth/change_password.html", {"user": user, "error": "Current password is incorrect"}, status_code=400)
    try: validate_password(new_password)
    except ValueError as exc: return templates.TemplateResponse(request, "auth/change_password.html", {"user": user, "error": str(exc)}, status_code=400)
    user.password_hash = hash_password(new_password); db.commit()
    return RedirectResponse("/profile?changed=1", 303)


@router.get("/forgot-password/")
def forgot_page(request: Request): return templates.TemplateResponse(request, "auth/forgot.html", {})


@router.post("/forgot-password/")
def forgot(request: Request, email: str = Form(), csrf: str = Form(), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); user = by_email(db, email)
    if user:
        raw = random_token(); db.add(PasswordResetToken(user_id=user.id, token_hash=hashlib.sha256(raw.encode()).hexdigest(), expires_at=datetime.now(UTC)+timedelta(hours=1))); db.commit()
        send_email(user.email, "IFE password reset", f"Reset: /auth/reset-password/{raw}")
    return templates.TemplateResponse(request, "auth/forgot.html", {"message": "If the account exists, reset instructions were sent."})


@router.get("/reset-password/{token}")
def reset_page(token: str, request: Request):
    return templates.TemplateResponse(request, "auth/reset.html", {"token": token})


@router.post("/reset-password/{token}")
def reset_password(token: str, request: Request, password: str = Form(), csrf: str = Form(), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    record = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash, PasswordResetToken.used_at.is_(None), PasswordResetToken.expires_at > datetime.now(UTC)))
    if not record:
        return templates.TemplateResponse(request, "auth/reset.html", {"token": token, "error": "This reset link is invalid or expired."}, status_code=400)
    try: validate_password(password)
    except ValueError as exc: return templates.TemplateResponse(request, "auth/reset.html", {"token": token, "error": str(exc)}, status_code=400)
    user = db.get(User, record.user_id); user.password_hash = hash_password(password); record.used_at = datetime.now(UTC); db.commit()
    return RedirectResponse("/auth/login/", 303)


@router.post("/api/token", response_model=TokenResponse)
def api_token(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = authenticate(db, payload.email, payload.password, request.client.host if request.client else "api")
    if not user: from fastapi import HTTPException; raise HTTPException(401, "Invalid credentials")
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/users/")
def users_page(request: Request, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    return templates.TemplateResponse(request, "auth/users.html", {"users": db.scalars(select(User).order_by(User.created_at.desc())).all()})


@router.get("/users/new/")
def create_user_page(request: Request, _: User = Depends(admin_user)): return templates.TemplateResponse(request, "auth/create_user.html", {})


@router.post("/users/new/")
def create_user(request: Request, email: str = Form(), display_name: str = Form(), password: str = Form(), role: str = Form("enduser"), csrf: str = Form(), _: User = Depends(admin_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    try: user = register_user(db, email, display_name, password); user.role = Role(role); db.commit()
    except ValueError as exc: return templates.TemplateResponse(request, "auth/create_user.html", {"error": str(exc)}, status_code=400)
    return RedirectResponse("/auth/users/", 303)


@router.post("/users/{user_id}/delete/")
def delete_user(user_id: int, request: Request, csrf: str = Form(), actor: User = Depends(admin_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); user = db.get(User, user_id)
    if user and user.id != actor.id: user.deleted_at = datetime.now(UTC); user.is_active = False; db.commit()
    return RedirectResponse("/auth/users/", 303)
