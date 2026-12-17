from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.authentication.dependencies import active_workspace_id, current_user
from src.core.config import settings
from src.core.csrf import validate_csrf
from src.core.templates import templates
from src.database.models import NetworkDiagnostic, User
from src.database.session import get_db
from src.network.service import parse_targets, probe

router = APIRouter(prefix="/network", tags=["network"])


@router.get("/")
def page(request: Request, workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    recent = db.scalars(select(NetworkDiagnostic).where(NetworkDiagnostic.workspace_id == workspace_id).order_by(NetworkDiagnostic.created_at.desc()).limit(50)).all()
    return templates.TemplateResponse(request, "network/index.html", {"user": user, "recent": recent, "max_targets": settings.network_max_targets})


@router.post("/")
def check(request: Request, targets: str = Form(), csrf: str = Form(), workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf)
    try: parsed = parse_targets(targets, settings.network_max_targets)
    except ValueError as exc: return templates.TemplateResponse(request, "network/index.html", {"user": user, "recent": [], "error": str(exc), "targets": targets, "max_targets": settings.network_max_targets}, status_code=400)
    results = [probe(target) for target in parsed]
    for result in results: db.add(NetworkDiagnostic(workspace_id=workspace_id, user_id=user.id, **result))
    db.commit()
    return templates.TemplateResponse(request, "network/index.html", {"user": user, "recent": results, "max_targets": settings.network_max_targets})

