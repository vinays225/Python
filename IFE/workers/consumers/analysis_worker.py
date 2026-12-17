import logging
import time

from sqlalchemy import select

from src.database.models import AnalysisJob
from src.database.session import SessionLocal
from src.ingestion.service import run_analysis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ife.worker")


def main() -> None:
    logger.info("IFE database analysis worker started")
    while True:
        with SessionLocal() as db:
            job = db.scalar(select(AnalysisJob).where(AnalysisJob.status == "queued").order_by(AnalysisJob.created_at).with_for_update(skip_locked=True))
            if job:
                logger.info("Processing job %s", job.id); run_analysis(db, job)
        time.sleep(2)


if __name__ == "__main__": main()

