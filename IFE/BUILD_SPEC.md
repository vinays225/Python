# IFE Build Specification

## Architecture

FastAPI serves a Jinja2 operational UI and a small JWT API surface. SQLAlchemy models provide workspace-owned investigations, evidence, jobs, reports, diagnostics, audit events, users, memberships, projects, and agent configuration. Alembic owns schema creation for PostgreSQL and SQLite development.

Evidence moves through `data/raw` to masked `data/processed`, then to `data/archive` when archived or expired. Checksums and audit events are recorded before analysis. In-process mode uses FastAPI background tasks; database-worker mode uses the `analysis_job_queue` table and row locking. Analysis produces persisted step progress, deterministic findings, incident severity roll-up, and generated HTML reports.

The agent orchestrator selects specialist agents for log, heap, thread, metrics, GC, or codebase evidence. The LLM facade has provider selection, retry, timeout configuration, and deterministic fallback. Provider SDK invocation is intentionally an optional deployment integration.

## Security boundaries

All domain reads and mutations scope records by the active session workspace. Super-admins can activate any workspace. Passwords use bcrypt, browser mutations require CSRF, login failures are rate-limited, deleted users cannot authenticate, and security headers are set globally.

## Known limitations

- The included forensic analyzers are deterministic keyword-based baselines, not full heap parsers, profilers, or static-analysis engines.
- PDF export is available through ReportLab; production branding and pagination require an organization-specific template.
- Email delivery is a logging scaffold until SMTP or an email provider is configured.
- Lifecycle cleanup runs hourly in-process and is also supplied as a scheduler-friendly command. Multi-instance deployments should use the command from one external scheduler.
- Local file storage is unsuitable for horizontally scaled deployment without a shared encrypted volume or object-storage adapter.
- Database jobs support row locking but do not yet include leases, dead-letter queues, or worker heartbeats.
