from __future__ import annotations

import hashlib
import html
import re
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.core.config import settings
from src.database.models import AnalysisJob, Artifact, AuditEvent, Investigation, Report, Severity

ALLOWED_SUFFIXES = {".log", ".txt", ".json", ".csv", ".hprof", ".dump", ".tdump", ".gz", ".zip"}
TEXT_SUFFIXES = {".log", ".txt", ".json", ".csv", ".tdump"}


def classify(filename: str) -> str:
    name = filename.lower()
    if "heap" in name or name.endswith((".hprof", ".dump")): return "heap"
    if "thread" in name or name.endswith(".tdump"): return "thread"
    if "gc" in name: return "gc"
    if "metric" in name or name.endswith(".csv"): return "metrics"
    if name.endswith(".zip"): return "codebase"
    return "log"


async def store_upload(db: Session, upload: UploadFile, incident: Investigation, user_id: int) -> Artifact:
    safe_name = Path(upload.filename or "artifact.bin").name
    suffix = Path(safe_name).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES: raise ValueError(f"Unsupported file type: {suffix or 'none'}")
    content = await upload.read(settings.max_artifact_size + 1)
    if len(content) > settings.max_artifact_size: raise ValueError("Artifact exceeds configured maximum size")
    digest = hashlib.sha256(content).hexdigest()
    target_dir = settings.upload_dir / str(incident.workspace_id) / str(incident.id); target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{digest[:12]}-{safe_name}"; target.write_bytes(content)
    artifact = Artifact(workspace_id=incident.workspace_id, investigation_id=incident.id, filename=safe_name, stored_path=str(target), artifact_type=classify(safe_name), content_type=upload.content_type or "application/octet-stream", size_bytes=len(content), checksum_sha256=digest, retention_until=datetime.now(UTC)+timedelta(days=settings.retention_days))
    if suffix in TEXT_SUFFIXES:
        text = content.decode("utf-8", errors="replace")
        masked = re.sub(r"(?i)(password|token|secret|api[_-]?key)\s*[:=]\s*\S+", r"\1=[MASKED]", text)
        processed_dir = settings.processed_dir / str(incident.workspace_id) / str(incident.id); processed_dir.mkdir(parents=True, exist_ok=True)
        processed = processed_dir / target.name; processed.write_text(masked, encoding="utf-8"); artifact.processed_path = str(processed)
    db.add(artifact); db.flush(); db.add(AuditEvent(workspace_id=incident.workspace_id, user_id=user_id, action="artifact.uploaded", entity_type="artifact", entity_id=artifact.id, details={"filename": safe_name, "checksum": digest})); db.commit(); db.refresh(artifact)
    return artifact


def run_analysis(db: Session, job: AnalysisJob) -> None:
    artifact = db.get(Artifact, job.artifact_id); job.status = "running"; job.started_at = datetime.now(UTC); db.commit()
    source = Path(artifact.processed_path or artifact.stored_path)
    steps = ["Validate evidence", "Chunk artifact", "Run forensic agents", "Generate report"]
    findings = []
    try:
        for number, label in enumerate(steps, 1):
            job.current_step = number; job.progress_percent = int(number / len(steps) * 100); job.step_log = [*job.step_log, label]; db.commit()
            if number == 2: chunks = max(1, (source.stat().st_size + settings.chunk_size - 1) // settings.chunk_size)
            if number == 3:
                text = source.read_text(encoding="utf-8", errors="replace") if source.suffix.lower() in TEXT_SUFFIXES else ""
                patterns = [("P1", "fatal|data loss|breach"), ("P2", "outofmemory|deadlock|exception|error"), ("P3", "warning|timeout|slow")]
                findings = [{"severity": severity, "summary": f"Matched indicator: {pattern}"} for severity, pattern in patterns if re.search(pattern, text, re.I)]
            if number == 4:
                investigation = db.get(Investigation, artifact.investigation_id)
                report_path = Path("reports/generated") / f"analysis-{job.id}.html"
                body = "".join(f"<li><strong>{html.escape(x['severity'])}</strong> {html.escape(x['summary'])}</li>" for x in findings) or "<li>No high-confidence indicators found.</li>"
                report_path.write_text(f"<!doctype html><title>{html.escape(investigation.incident_number)}</title><h1>{html.escape(investigation.title)}</h1><p>Artifact: {html.escape(artifact.filename)}</p><ul>{body}</ul>", encoding="utf-8")
                db.add(Report(workspace_id=artifact.workspace_id, investigation_id=investigation.id, analysis_job_id=job.id, title=f"Analysis of {artifact.filename}", html_path=str(report_path)))
                if findings:
                    order = {"P1": 1, "P2": 2, "P3": 3, "P4": 4, "PENDING": 9}; highest = min((x["severity"] for x in findings), key=lambda x: order[x]); investigation.severity = Severity(highest)
        job.result_json = {"artifact_type": artifact.artifact_type, "chunks": chunks, "findings": findings}; job.status = "completed"; job.completed_at = datetime.now(UTC); db.commit()
    except Exception as exc:
        job.status = "failed"; job.error = str(exc); job.completed_at = datetime.now(UTC); db.commit(); raise


def archive_artifact(db: Session, artifact: Artifact) -> None:
    source = Path(artifact.stored_path); destination = settings.archive_dir / str(artifact.workspace_id) / source.name; destination.parent.mkdir(parents=True, exist_ok=True)
    if source.exists(): shutil.move(str(source), destination)
    artifact.stored_path = str(destination); artifact.lifecycle_status = "archived"; db.commit()


def cleanup_expired(db: Session) -> int:
    artifacts = db.scalars(select(Artifact).where(Artifact.retention_until < datetime.now(UTC), Artifact.lifecycle_status == "active")).all()
    for artifact in artifacts: archive_artifact(db, artifact)
    return len(artifacts)


def export_report_pdf(report: Report) -> Path:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen.canvas import Canvas

    target = Path("reports/generated") / f"report-{report.id}.pdf"
    canvas = Canvas(str(target), pagesize=LETTER)
    canvas.setTitle(report.title); canvas.setFont("Helvetica-Bold", 16); canvas.drawString(54, 740, report.title[:80])
    canvas.setFont("Helvetica", 10); canvas.drawString(54, 716, f"IFE report #{report.id}")
    canvas.drawString(54, 696, f"HTML source: {report.html_path}"[:100]); canvas.save()
    report.pdf_path = str(target)
    return target
