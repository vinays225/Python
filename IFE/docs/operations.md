# Operations

Use `scripts/cleanup_artifacts.py` from a scheduler for retention enforcement. Run the database worker as a separately supervised process when `ANALYSIS_QUEUE_MODE=database_worker`. Back up PostgreSQL and `data/` together so database records and evidence remain consistent.

