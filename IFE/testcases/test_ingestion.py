from datetime import UTC, datetime, timedelta
from pathlib import Path

from src.database.models import AnalysisJob, Artifact, Investigation, User, Workspace
from src.database.session import SessionLocal
from src.ingestion.service import cleanup_expired, run_analysis


def test_analysis_progress_report_and_severity(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path); Path("reports/generated").mkdir(parents=True)
    evidence = tmp_path / "error.log"; evidence.write_text("fatal exception and timeout", encoding="utf-8")
    with SessionLocal() as db:
        ws = Workspace(name="Analysis", slug="analysis"); user = User(email="a@b.test", display_name="A", password_hash="x")
        db.add_all([ws, user]); db.flush()
        incident = Investigation(workspace_id=ws.id, incident_number="IFE-1", title="Failure", created_by_id=user.id)
        db.add(incident); db.flush()
        artifact = Artifact(workspace_id=ws.id, investigation_id=incident.id, filename="error.log", stored_path=str(evidence), artifact_type="log", size_bytes=evidence.stat().st_size, checksum_sha256="a" * 64)
        db.add(artifact); db.flush(); job = AnalysisJob(workspace_id=ws.id, artifact_id=artifact.id); db.add(job); db.commit()
        run_analysis(db, job)
        assert job.status == "completed" and job.progress_percent == 100
        assert incident.severity.value == "P1"
        assert Path("reports/generated/analysis-1.html").exists()


def test_lifecycle_cleanup_archives(tmp_path, monkeypatch):
    from src.ingestion import service
    monkeypatch.setattr(service.settings, "archive_dir", tmp_path / "archive")
    evidence = tmp_path / "old.log"; evidence.write_text("old", encoding="utf-8")
    with SessionLocal() as db:
        ws = Workspace(name="Retention", slug="retention"); user = User(email="r@b.test", display_name="R", password_hash="x")
        db.add_all([ws, user]); db.flush(); incident = Investigation(workspace_id=ws.id, incident_number="IFE-2", title="Old", created_by_id=user.id); db.add(incident); db.flush()
        artifact = Artifact(workspace_id=ws.id, investigation_id=incident.id, filename="old.log", stored_path=str(evidence), artifact_type="log", size_bytes=3, checksum_sha256="b" * 64, retention_until=datetime.now(UTC)-timedelta(days=1)); db.add(artifact); db.commit()
        assert cleanup_expired(db) == 1
        assert artifact.lifecycle_status == "archived"
