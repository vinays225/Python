from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.authentication.dependencies import active_workspace_id, current_user
from src.core.config import settings
from src.core.csrf import validate_csrf
from src.database.models import AnalysisJob, Artifact, Investigation, Report, User
from src.database.session import SessionLocal, get_db
from src.ingestion.service import archive_artifact, export_report_pdf, run_analysis, store_upload

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


def background_analysis(job_id: int):
    with SessionLocal() as db:
        job = db.get(AnalysisJob, job_id)
        if job: run_analysis(db, job)


@router.post("/investigations/{incident_id}/upload/")
async def upload(incident_id: int, request: Request, background: BackgroundTasks, artifact_file: UploadFile = File(), csrf: str = Form(), workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); incident = db.scalar(select(Investigation).where(Investigation.id == incident_id, Investigation.workspace_id == workspace_id))
    if not incident: from fastapi import HTTPException; raise HTTPException(404)
    try: artifact = await store_upload(db, artifact_file, incident, user.id)
    except ValueError as exc: from fastapi import HTTPException; raise HTTPException(400, str(exc)) from exc
    job = AnalysisJob(workspace_id=workspace_id, artifact_id=artifact.id); db.add(job); db.commit(); db.refresh(job)
    if settings.analysis_queue_mode == "in_process": background.add_task(background_analysis, job.id)
    return RedirectResponse(f"/investigations/{incident.id}/", 303)


@router.get("/artifacts/{artifact_id}/download/")
def download(artifact_id: int, workspace_id: int = Depends(active_workspace_id), _: User = Depends(current_user), db: Session = Depends(get_db)):
    artifact = db.scalar(select(Artifact).where(Artifact.id == artifact_id, Artifact.workspace_id == workspace_id))
    if not artifact or not Path(artifact.stored_path).exists(): from fastapi import HTTPException; raise HTTPException(404)
    return FileResponse(artifact.stored_path, filename=artifact.filename)


@router.post("/artifacts/{artifact_id}/archive/")
def archive(artifact_id: int, request: Request, csrf: str = Form(), workspace_id: int = Depends(active_workspace_id), _: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); artifact = db.scalar(select(Artifact).where(Artifact.id == artifact_id, Artifact.workspace_id == workspace_id))
    if not artifact: from fastapi import HTTPException; raise HTTPException(404)
    archive_artifact(db, artifact); return RedirectResponse(f"/investigations/{artifact.investigation_id}/", 303)


@router.post("/artifacts/{artifact_id}/delete/")
def delete(artifact_id: int, request: Request, csrf: str = Form(), workspace_id: int = Depends(active_workspace_id), _: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_csrf(request, csrf); artifact = db.scalar(select(Artifact).where(Artifact.id == artifact_id, Artifact.workspace_id == workspace_id))
    if not artifact: from fastapi import HTTPException; raise HTTPException(404)
    artifact.lifecycle_status = "deleted"; db.commit(); return RedirectResponse(f"/investigations/{artifact.investigation_id}/", 303)


@router.get("/reports/{report_id}/pdf/")
def report_pdf(report_id: int, workspace_id: int = Depends(active_workspace_id), _: User = Depends(current_user), db: Session = Depends(get_db)):
    report = db.scalar(select(Report).where(Report.id == report_id, Report.workspace_id == workspace_id))
    if not report: from fastapi import HTTPException; raise HTTPException(404)
    path = export_report_pdf(report); db.commit()
    return FileResponse(path, filename=f"ife-report-{report.id}.pdf", media_type="application/pdf")
