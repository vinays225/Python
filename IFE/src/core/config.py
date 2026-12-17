from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class Settings:
    app_name: str = "Incident Forensic Engine"
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./ife.db"))
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", "dev-only-change-this-secret-key-now"))
    app_base_url: str = field(default_factory=lambda: os.getenv("APP_BASE_URL", "http://localhost:8001"))
    session_https_only: bool = field(default_factory=lambda: _bool("SESSION_HTTPS_ONLY"))
    password_min_length: int = field(default_factory=lambda: int(os.getenv("PASSWORD_MIN_LENGTH", "12")))
    enable_api_docs: bool = field(default_factory=lambda: _bool("ENABLE_API_DOCS"))
    cors_origins: list[str] = field(default_factory=lambda: [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:8001").split(",") if x.strip()])
    upload_dir: Path = field(default_factory=lambda: Path(os.getenv("ARTIFACT_UPLOAD_DIR", "data/raw")))
    processed_dir: Path = field(default_factory=lambda: Path(os.getenv("ARTIFACT_PROCESSED_DIR", "data/processed")))
    quarantine_dir: Path = field(default_factory=lambda: Path(os.getenv("ARTIFACT_QUARANTINE_DIR", "data/quarantine")))
    archive_dir: Path = field(default_factory=lambda: Path(os.getenv("ARTIFACT_ARCHIVE_DIR", "data/archive")))
    retention_days: int = field(default_factory=lambda: int(os.getenv("ARTIFACT_RETENTION_DAYS", "90")))
    max_artifact_size: int = field(default_factory=lambda: int(os.getenv("MAX_ARTIFACT_SIZE_BYTES", "52428800")))
    chunk_size: int = field(default_factory=lambda: int(os.getenv("ARTIFACT_CHUNK_SIZE_BYTES", "1048576")))
    network_max_targets: int = field(default_factory=lambda: int(os.getenv("NETWORK_MAX_TARGETS", "25")))
    analysis_queue_mode: str = field(default_factory=lambda: os.getenv("ANALYSIS_QUEUE_MODE", "in_process"))
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "disabled"))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", ""))

    def ensure_directories(self) -> None:
        for path in (self.upload_dir, self.processed_dir, self.quarantine_dir, self.archive_dir, Path("reports/generated")):
            path.mkdir(parents=True, exist_ok=True)

    def validate_runtime(self) -> None:
        if self.app_env == "production" and (len(self.secret_key) < 32 or "change" in self.secret_key):
            raise RuntimeError("Production requires a strong SECRET_KEY")
        if self.app_env == "production" and not self.session_https_only:
            raise RuntimeError("SESSION_HTTPS_ONLY must be true in production")
        if self.analysis_queue_mode not in {"in_process", "database_worker"}:
            raise RuntimeError("ANALYSIS_QUEUE_MODE must be in_process or database_worker")


settings = Settings()

