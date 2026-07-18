from app.models import DocumentJob
from app.tasks import process_document


def test_process_document_updates_job_to_completed(db_session, tmp_path):
    document_path = tmp_path / "document.txt"

    document_path.write_text(
        "This is a document.\nIt has two lines.",
        encoding="utf-8",
    )

    job = DocumentJob(
        original_filename="document.txt",
        stored_path=str(document_path),
        status="QUEUED",
    )

    db_session.add(job)
    db_session.commit()

    job_id = job.id

    process_document(job_id, str(document_path))

    db_session.expire_all()
    updated_job = db_session.get(DocumentJob, job_id)

    assert updated_job is not None
    assert updated_job.status == "COMPLETED"
    assert updated_job.attempt_count == 1
    assert updated_job.error_message is None
    assert updated_job.result_json == {
        "character_count": 37,
        "word_count": 8,
        "line_count": 2,
    }


def test_process_document_marks_job_failed_when_file_missing(db_session):
    job = DocumentJob(
        original_filename="missing.txt",
        stored_path="storage/missing.txt",
        status="QUEUED",
    )

    db_session.add(job)
    db_session.commit()

    job_id = job.id

    try:
        process_document(job_id, "storage/missing.txt")
    except FileNotFoundError:
        pass

    db_session.expire_all()
    updated_job = db_session.get(DocumentJob, job_id)

    assert updated_job is not None
    assert updated_job.status == "FAILED"
    assert updated_job.attempt_count == 1
    assert "File not found" in updated_job.error_message
