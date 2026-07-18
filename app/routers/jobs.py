import logging
import shutil
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DocumentJob
from app.schemas import DocumentJobRead, JobStatusCount, JobStatusSummary
from app.tasks import process_document

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])

STORAGE_DIR = Path("storage")
STORAGE_DIR.mkdir(exist_ok=True)

VALID_STATUSES = {"QUEUED", "PROCESSING", "COMPLETED", "FAILED"}

DBSession = Annotated[Session, Depends(get_db)]
UploadedFile = Annotated[UploadFile, File()]
StatusQuery = Annotated[str | None, Query()]
LimitQuery = Annotated[int, Query(ge=1, le=100)]
OffsetQuery = Annotated[int, Query(ge=0)]


@router.post("/upload", response_model=DocumentJobRead, status_code=201)
def upload_document(
    file: UploadedFile,
    db: DBSession,
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    if not file.filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Only .txt files are supported in this first version.",
        )

    safe_filename = file.filename.replace(" ", "_")
    unique_filename = f"{uuid4()}_{safe_filename}"
    stored_path = STORAGE_DIR / unique_filename

    with open(stored_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    job = DocumentJob(
        original_filename=file.filename,
        stored_path=str(stored_path),
        status="QUEUED",
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    logger.info(
        "job_created",
        extra={
            "job_id": job.id,
            "job_status": job.status,
            "document_filename": job.original_filename,
            "attempt_count": job.attempt_count,
        },
    )

    process_document.delay(job.id, str(stored_path))

    logger.info(
        "job_queued",
        extra={
            "job_id": job.id,
            "job_status": job.status,
            "document_filename": job.original_filename,
            "attempt_count": job.attempt_count,
        },
    )

    return job


@router.get("/", response_model=list[DocumentJobRead])
def list_jobs(
    db: DBSession,
    status: StatusQuery = None,
    limit: LimitQuery = 20,
    offset: OffsetQuery = 0,
):
    query = db.query(DocumentJob)

    if status is not None:
        normalized_status = status.upper()

        if normalized_status not in VALID_STATUSES:
            raise HTTPException(
                status_code=400,
                detail=f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}.",
            )

        query = query.filter(DocumentJob.status == normalized_status)

    return (
        query.order_by(DocumentJob.created_at.desc()).offset(offset).limit(limit).all()
    )


@router.get("/reports/status-summary", response_model=JobStatusSummary)
def get_status_summary(db: DBSession):
    rows = (
        db.query(DocumentJob.status, func.count(DocumentJob.id))
        .group_by(DocumentJob.status)
        .order_by(DocumentJob.status)
        .all()
    )

    by_status = [JobStatusCount(status=status, count=count) for status, count in rows]

    total = sum(item.count for item in by_status)

    return JobStatusSummary(total=total, by_status=by_status)


@router.get("/{job_id}", response_model=DocumentJobRead)
def get_job(job_id: str, db: DBSession):
    job = db.get(DocumentJob, job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    return job


@router.post("/{job_id}/retry", response_model=DocumentJobRead)
def retry_job(job_id: str, db: DBSession):
    job = db.get(DocumentJob, job_id)

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    if job.status != "FAILED":
        raise HTTPException(
            status_code=400,
            detail="Only failed jobs can be retried.",
        )

    if job.attempt_count >= job.max_attempts:
        raise HTTPException(
            status_code=400,
            detail="Maximum retry attempts reached.",
        )

    job.status = "QUEUED"
    job.error_message = None
    job.result_json = None

    db.commit()
    db.refresh(job)

    process_document.delay(job.id, job.stored_path)

    logger.info(
        "job_retry_queued",
        extra={
            "job_id": job.id,
            "job_status": job.status,
            "document_filename": job.original_filename,
            "attempt_count": job.attempt_count,
        },
    )

    return job
