from src.database.session import SessionLocal
from src.ingestion.service import cleanup_expired

with SessionLocal() as db:
    print(f"Archived {cleanup_expired(db)} expired artifacts")

