# Demo Commands

These commands demonstrate the main project workflow.

## Start the Application

```powershell
docker compose up --build
```

API docs:

```text
http://localhost:8000/docs
```

---

## Run Migrations

```powershell
docker compose run --rm api alembic upgrade head
```

---

## Health Check

```powershell
curl.exe -i http://localhost:8000/health
```

Expected behavior:

- Returns `{"status":"ok"}`
- Includes an `x-request-id` response header

---

## Health Check With Manual Request ID

```powershell
curl.exe -i -H "X-Request-ID: manual-test-001" http://localhost:8000/health
```

Expected behavior:

```text
x-request-id: manual-test-001
```

---

## Create a Sample File

```powershell
@"
This is a sample document.
The background worker should count the words, lines, and characters.
"@ | Set-Content sample.txt
```

---

## Upload a Document

```powershell
curl.exe -F "file=@sample.txt" http://localhost:8000/jobs/upload
```

Expected response includes:

```json
{
  "original_filename": "sample.txt",
  "status": "QUEUED",
  "attempt_count": 0,
  "max_attempts": 3
}
```

---

## List Jobs

```powershell
curl.exe http://localhost:8000/jobs/
```

---

## Filter Completed Jobs

```powershell
curl.exe "http://localhost:8000/jobs/?status=COMPLETED&limit=10&offset=0"
```

---

## Get Status Summary

```powershell
curl.exe http://localhost:8000/jobs/reports/status-summary
```

Expected response shape:

```json
{
  "total": 1,
  "by_status": [
    {
      "status": "COMPLETED",
      "count": 1
    }
  ]
}
```

---

## Run Tests

```powershell
docker compose run --rm test pytest -v
```

Expected result:

```text
16 passed
```

---

## Run Ruff

```powershell
docker compose run --rm test ruff format --check app tests
docker compose run --rm test ruff check app tests
```

Expected result:

```text
All checks passed!
```