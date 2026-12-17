from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.authentication.dependencies import active_workspace_id, current_user
from src.core.csrf import validate_csrf
from src.core.templates import templates
from src.database.models import AnalysisJob, Artifact, Investigation, Project, User
from src.database.session import get_db

router = APIRouter(prefix="/investigations", tags=["investigations"])


@router.get("/")
def index(request: Request, workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    incidents = db.scalars(select(Investigation).where(Investigation.workspace_id == workspace_id).order_by(Investigation.created_at.desc())).all()
    return templates.TemplateResponse(request, "investigation/index.html", {"user": user, "incidents": incidents})


@router.get("/new/")
def new_page(request: Request, workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    projects = db.scalars(select(Project).where(Project.workspace_id == workspace_id)).all()
    return templates.TemplateResponse(request, "investigation/new.html", {"user": user, "projects": projects})


@router.post("/new/")
def create(request: Request, title: str = Form(), description: str = Form(""), category: str = Form("general"), environment: str = Form("unknown"), application: str = Form(""), team: str = Form(""), tags: str = Form(""), timezone: str = Form("UTC"), project_id: int | None = Form(None), csrf: str = Form(), workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    seq = (db.scalar(select(func.count()).select_from(Investigation).where(Investigation.workspace_id == workspace_id)) or 0) + 1
    incident = Investigation(workspace_id=workspace_id, project_id=project_id, incident_number=f"IFE-{datetime.now():%Y%m%d}-{seq:04d}", title=title.strip(), description=description.strip(), category=category, environment=environment, application=application, team=team, tags=[x.strip() for x in tags.split(",") if x.strip()], timezone=timezone, created_by_id=user.id)
    db.add(incident); db.commit(); db.refresh(incident)
    return RedirectResponse(f"/investigations/{incident.id}/", 303)


@router.get("/{incident_id}/")
def detail(incident_id: int, request: Request, workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    incident = db.scalar(select(Investigation).where(Investigation.id == incident_id, Investigation.workspace_id == workspace_id))
    if not incident: from fastapi import HTTPException; raise HTTPException(404)
    jobs = db.scalars(select(AnalysisJob).join(Artifact, Artifact.id == AnalysisJob.artifact_id).where(Artifact.investigation_id == incident.id).order_by(AnalysisJob.created_at.desc())).all()
    return templates.TemplateResponse(request, "investigation/detail.html", {"user": user, "incident": incident, "jobs": jobs})


@router.get("/{incident_id}/codebase/")
def codebase(incident_id: int, request: Request, workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    incident = db.scalar(select(Investigation).where(Investigation.id == incident_id, Investigation.workspace_id == workspace_id))
    if not incident: from fastapi import HTTPException; raise HTTPException(404)
    return templates.TemplateResponse(request, "investigation/codebase.html", {"user": user, "incident": incident})

