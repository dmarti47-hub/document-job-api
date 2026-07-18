import app.routers.jobs as jobs_router
from app.models import DocumentJob


def test_upload_txt_file_creates_queued_job(client, monkeypatch):
    queued_jobs = []

    def fake_delay(job_id: str, stored_path: str):
        queued_jobs.append(
            {
                "job_id": job_id,
                "stored_path": stored_path,
            }
        )

    monkeypatch.setattr(jobs_router.process_document, "delay", fake_delay)

    files = {
        "file": (
            "sample.txt",
            b"This is a test document.\nIt has two lines.",
            "text/plain",
        )
    }

    response = client.post("/jobs/upload", files=files)

    assert response.status_code == 201

    data = response.json()

    assert data["original_filename"] == "sample.txt"
    assert data["status"] == "QUEUED"
    assert data["attempt_count"] == 0
    assert data["max_attempts"] == 3
    assert data["result_json"] is None
    assert data["error_message"] is None
    assert len(queued_jobs) == 1
    assert queued_jobs[0]["job_id"] == data["id"]


def test_upload_rejects_non_txt_file(client):
    files = {
        "file": (
            "sample.pdf",
            b"This is not really a PDF, but the extension should fail.",
            "application/pdf",
        )
    }

    response = client.post("/jobs/upload", files=files)

    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "Only .txt files are supported in this first version."
    )


def test_list_jobs_returns_uploaded_jobs(client, monkeypatch):
    def fake_delay(job_id: str, stored_path: str):
        return None

    monkeypatch.setattr(jobs_router.process_document, "delay", fake_delay)

    files = {
        "file": (
            "sample.txt",
            b"Backend tests are good portfolio proof.",
            "text/plain",
        )
    }

    upload_response = client.post("/jobs/upload", files=files)

    assert upload_response.status_code == 201

    list_response = client.get("/jobs/")

    assert list_response.status_code == 200

    jobs = list_response.json()

    assert len(jobs) == 1
    assert jobs[0]["original_filename"] == "sample.txt"
    assert jobs[0]["status"] == "QUEUED"


def test_list_jobs_filters_by_status(client, db_session):
    completed_job = DocumentJob(
        original_filename="completed.txt",
        stored_path="storage/completed.txt",
        status="COMPLETED",
        result_json={"word_count": 5},
    )

    failed_job = DocumentJob(
        original_filename="failed.txt",
        stored_path="storage/failed.txt",
        status="FAILED",
        error_message="Example failure.",
    )

    db_session.add_all([completed_job, failed_job])
    db_session.commit()

    response = client.get("/jobs/?status=FAILED")

    assert response.status_code == 200

    jobs = response.json()

    assert len(jobs) == 1
    assert jobs[0]["original_filename"] == "failed.txt"
    assert jobs[0]["status"] == "FAILED"


def test_list_jobs_rejects_invalid_status(client):
    response = client.get("/jobs/?status=BROKEN")

    assert response.status_code == 400
    assert (
        response.json()["detail"]
        == "Status must be one of: COMPLETED, FAILED, PROCESSING, QUEUED."
    )


def test_list_jobs_supports_pagination(client, db_session):
    first_job = DocumentJob(
        original_filename="first.txt",
        stored_path="storage/first.txt",
        status="QUEUED",
    )

    second_job = DocumentJob(
        original_filename="second.txt",
        stored_path="storage/second.txt",
        status="QUEUED",
    )

    db_session.add_all([first_job, second_job])
    db_session.commit()

    response = client.get("/jobs/?limit=1&offset=0")

    assert response.status_code == 200

    jobs = response.json()

    assert len(jobs) == 1


def test_status_summary_report(client, db_session):
    jobs = [
        DocumentJob(
            original_filename="queued.txt",
            stored_path="storage/queued.txt",
            status="QUEUED",
        ),
        DocumentJob(
            original_filename="completed.txt",
            stored_path="storage/completed.txt",
            status="COMPLETED",
            result_json={"word_count": 10},
        ),
        DocumentJob(
            original_filename="failed.txt",
            stored_path="storage/failed.txt",
            status="FAILED",
            error_message="Example failure.",
        ),
    ]

    db_session.add_all(jobs)
    db_session.commit()

    response = client.get("/jobs/reports/status-summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert {"status": "QUEUED", "count": 1} in data["by_status"]
    assert {"status": "COMPLETED", "count": 1} in data["by_status"]
    assert {"status": "FAILED", "count": 1} in data["by_status"]


def test_get_job_by_id(client, monkeypatch):
    def fake_delay(job_id: str, stored_path: str):
        return None

    monkeypatch.setattr(jobs_router.process_document, "delay", fake_delay)

    files = {
        "file": (
            "sample.txt",
            b"Fetch this job by ID.",
            "text/plain",
        )
    }

    upload_response = client.post("/jobs/upload", files=files)

    assert upload_response.status_code == 201

    job_id = upload_response.json()["id"]

    get_response = client.get(f"/jobs/{job_id}")

    assert get_response.status_code == 200

    data = get_response.json()

    assert data["id"] == job_id
    assert data["original_filename"] == "sample.txt"


def test_get_job_returns_404_for_missing_job(client):
    missing_job_id = "00000000-0000-0000-0000-000000000000"

    response = client.get(f"/jobs/{missing_job_id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Job not found."


def test_retry_failed_job_sets_status_to_queued(client, db_session, monkeypatch):
    queued_jobs = []

    def fake_delay(job_id: str, stored_path: str):
        queued_jobs.append(
            {
                "job_id": job_id,
                "stored_path": stored_path,
            }
        )

    monkeypatch.setattr(jobs_router.process_document, "delay", fake_delay)

    job = DocumentJob(
        original_filename="failed.txt",
        stored_path="storage/failed.txt",
        status="FAILED",
        attempt_count=1,
        max_attempts=3,
        error_message="Previous processing error.",
    )

    db_session.add(job)
    db_session.commit()

    job_id = job.id

    response = client.post(f"/jobs/{job_id}/retry")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == job_id
    assert data["status"] == "QUEUED"
    assert data["attempt_count"] == 1
    assert data["max_attempts"] == 3
    assert data["error_message"] is None
    assert data["result_json"] is None
    assert len(queued_jobs) == 1


def test_retry_rejects_non_failed_job(client, db_session):
    job = DocumentJob(
        original_filename="processing.txt",
        stored_path="storage/processing.txt",
        status="PROCESSING",
    )

    db_session.add(job)
    db_session.commit()

    job_id = job.id

    response = client.post(f"/jobs/{job_id}/retry")

    assert response.status_code == 400
    assert response.json()["detail"] == "Only failed jobs can be retried."


def test_retry_rejects_job_at_max_attempts(client, db_session):
    job = DocumentJob(
        original_filename="failed.txt",
        stored_path="storage/failed.txt",
        status="FAILED",
        attempt_count=3,
        max_attempts=3,
        error_message="Still broken.",
    )

    db_session.add(job)
    db_session.commit()

    job_id = job.id

    response = client.post(f"/jobs/{job_id}/retry")

    assert response.status_code == 400
    assert response.json()["detail"] == "Maximum retry attempts reached."
