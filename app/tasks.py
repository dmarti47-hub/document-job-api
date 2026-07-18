import logging
import os
from datetime import datetime

from celery import Celery
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import DocumentJob

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "document_jobs",
    broker=REDIS_URL,
    backend=REDIS_URL,
)


@celery_app.task(name="process_document")
def process_document(job_id: str, stored_path: str) -> dict:
    db: Session = SessionLocal()
    job: DocumentJob | None = None

    try:
        job = db.get(DocumentJob, job_id)

        if job is None:
            logger.warning(
                "job_not_found",
                extra={"job_id": job_id},
            )

            return {"error": f"Job {job_id} not found"}

        if job.status == "COMPLETED":
            logger.info(
                "job_already_completed",
                extra={
                    "job_id": job.id,
                    "job_status": job.status,
                    "attempt_count": job.attempt_count,
                },
            )

            return job.result_json or {}

        job.status = "PROCESSING"
        job.attempt_count += 1
        job.updated_at = datetime.utcnow()
        db.commit()

        logger.info(
            "job_processing_started",
            extra={
                "job_id": job.id,
                "job_status": job.status,
                "document_filename": job.original_filename,
                "attempt_count": job.attempt_count,
            },
        )

        if not os.path.exists(stored_path):
            raise FileNotFoundError(f"File not found: {stored_path}")

        with open(stored_path, encoding="utf-8") as file:
            content = file.read()

        words = content.split()
        lines = content.splitlines()

        result = {
            "character_count": len(content),
            "word_count": len(words),
            "line_count": len(lines),
        }

        job.status = "COMPLETED"
        job.result_json = result
        job.error_message = None
        job.updated_at = datetime.utcnow()
        db.commit()

        logger.info(
            "job_processing_completed",
            extra={
                "job_id": job.id,
                "job_status": job.status,
                "document_filename": job.original_filename,
                "attempt_count": job.attempt_count,
            },
        )

        return result

    except Exception as exc:
        if job is None:
            job = db.get(DocumentJob, job_id)

        if job is not None:
            job.status = "FAILED"
            job.error_message = str(exc)
            job.updated_at = datetime.utcnow()
            db.commit()

            logger.exception(
                "job_processing_failed",
                extra={
                    "job_id": job.id,
                    "job_status": job.status,
                    "document_filename": job.original_filename,
                    "attempt_count": job.attempt_count,
                },
            )

        raise

    finally:
        db.close()
