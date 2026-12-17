import re

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.authentication.dependencies import current_user
from src.core.csrf import validate_csrf
from src.core.templates import templates
from src.database.models import Project, User, Workspace, WorkspaceMember
from src.database.session import get_db

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("/")
def list_workspaces(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Workspace) if user.is_super_admin else select(Workspace).join(WorkspaceMember).where(WorkspaceMember.user_id == user.id)
    return templates.TemplateResponse(request, "workspaces/index.html", {"user": user, "workspaces": db.scalars(query).all(), "active_id": request.session.get("workspace_id")})


@router.post("/new/")
def new_workspace(request: Request, name: str = Form(), csrf: str = Form(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    workspace = Workspace(name=name.strip(), slug=f"{slug}-{user.id}"); db.add(workspace); db.flush(); db.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id, is_admin=True)); db.commit()
    request.session["workspace_id"] = workspace.id
    return RedirectResponse("/workspaces/", 303)


@router.post("/{workspace_id}/activate/")
def activate(workspace_id: int, request: Request, csrf: str = Form(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    if not user.is_super_admin and not db.scalar(select(WorkspaceMember).where(WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.user_id == user.id)):
        from fastapi import HTTPException; raise HTTPException(403, "Workspace access denied")
    request.session["workspace_id"] = workspace_id
    return RedirectResponse("/dashboard", 303)


@router.post("/{workspace_id}/projects/")
def new_project(workspace_id: int, request: Request, name: str = Form(), description: str = Form(""), csrf: str = Form(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    member = db.scalar(select(WorkspaceMember).where(WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.user_id == user.id))
    if not user.is_super_admin and not (member and member.is_admin): from fastapi import HTTPException; raise HTTPException(403)
    db.add(Project(workspace_id=workspace_id, name=name.strip(), description=description.strip())); db.commit()
    return RedirectResponse("/workspaces/", 303)

