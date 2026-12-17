import asyncio
from contextlib import asynccontextmanager, suppress
from time import perf_counter

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, RedirectResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

from src.admin.routes import router as admin_router
from src.authentication.dependencies import active_workspace_id, current_user
from src.authentication.routes import router as auth_router
from src.core.config import settings
from src.core.logging import configure_logging
from src.core.metrics import REQUESTS, render_metrics
from src.core.templates import templates
from src.database.base import Base
from src.database.models import AnalysisJob, Artifact, Investigation, User
from src.database.seeders import seed_reference_data
from src.database.session import SessionLocal, engine, get_db
from src.ingestion.routes import router as ingestion_router
from src.ingestion.service import cleanup_expired
from src.investigation.routes import router as investigation_router
from src.network.routes import router as network_router
from src.workspaces.routes import router as workspace_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging(); settings.validate_runtime(); settings.ensure_directories()
    Base.metadata.create_all(engine)
    with SessionLocal() as db: seed_reference_data(db)

    async def lifecycle_scheduler():
        while True:
            await asyncio.sleep(3600)
            with SessionLocal() as db: cleanup_expired(db)

    cleanup_task = asyncio.create_task(lifecycle_scheduler())
    yield
    cleanup_task.cancel()
    with suppress(asyncio.CancelledError): await cleanup_task


app = FastAPI(title=settings.app_name, docs_url="/docs" if settings.enable_api_docs else None, redoc_url=None, lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, https_only=settings.session_https_only, same_site="lax", session_cookie="ife_session")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
app.mount("/static", StaticFiles(directory="src/static"), name="static")


@app.middleware("http")
async def security_and_context(request: Request, call_next):
    started = perf_counter(); request.state.request_id = request.headers.get("X-Request-ID", __import__("secrets").token_hex(8))
    response = await call_next(request); REQUESTS[(request.method, response.status_code)] += 1
    response.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin", "Content-Security-Policy": "default-src 'self'; style-src 'self'; script-src 'self'", "X-Request-ID": request.state.request_id, "X-Response-Time": f"{(perf_counter()-started)*1000:.1f}ms"})
    return response


app.include_router(auth_router); app.include_router(workspace_router); app.include_router(investigation_router); app.include_router(ingestion_router); app.include_router(network_router); app.include_router(admin_router)


@app.get("/", include_in_schema=False)
def root(): return RedirectResponse("/auth/login/", 302)


@app.get("/dashboard")
def dashboard(request: Request, workspace_id: int = Depends(active_workspace_id), user: User = Depends(current_user), db: Session = Depends(get_db)):
    incidents = db.query(Investigation).filter_by(workspace_id=workspace_id).order_by(Investigation.created_at.desc()).limit(6).all()
    stats = {"incidents": db.query(Investigation).filter_by(workspace_id=workspace_id).count(), "artifacts": db.query(Artifact).filter_by(workspace_id=workspace_id).count(), "queued": db.query(AnalysisJob).filter_by(workspace_id=workspace_id, status="queued").count()}
    return templates.TemplateResponse(request, "dashboard.html", {"user": user, "incidents": incidents, "stats": stats})


@app.get("/profile")
def profile(request: Request, user: User = Depends(current_user)): return templates.TemplateResponse(request, "auth/profile.html", {"user": user})


@app.get("/health")
@app.get("/healthz")
def health(): return {"status": "ok"}


@app.get("/readyz")
def ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1")); return {"status": "ready"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics(): return render_metrics()
