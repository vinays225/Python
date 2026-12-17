from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.llm_client import MODEL_CATALOG
from src.authentication.dependencies import admin_user
from src.core.csrf import validate_csrf
from src.core.templates import templates
from src.database.models import AgentConfig, User
from src.database.session import get_db

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/ai-models/")
def models(request: Request, user: User = Depends(admin_user)): return templates.TemplateResponse(request, "admin/models.html", {"user": user, "catalog": MODEL_CATALOG})


@router.get("/agents/")
def agents(request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)): return templates.TemplateResponse(request, "admin/agents.html", {"user": user, "agents": db.scalars(select(AgentConfig).order_by(AgentConfig.name)).all()})


@router.post("/agents/{agent_id}/toggle/")
def toggle(agent_id: int, request: Request, csrf: str = Form(), _: User = Depends(admin_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); agent = db.get(AgentConfig, agent_id)
    if agent: agent.enabled = not agent.enabled; db.commit()
    return RedirectResponse("/admin/agents/", 303)

