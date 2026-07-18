# Document Job API

A production-style backend API for uploading documents, queueing background processing jobs, tracking job status, and storing processing results.

This project demonstrates a real backend architecture using **FastAPI**, **PostgreSQL**, **Redis**, **Celery**, **Docker**, **Alembic**, automated tests, structured logging, and CI checks.

---

## What This Project Shows

This project was built as a backend engineering portfolio project. It demonstrates:

- REST API design with FastAPI
- PostgreSQL database modeling with SQLAlchemy
- Alembic database migrations
- Redis-backed background job queue
- Celery worker processing
- File upload handling
- Job status tracking
- Manual retry workflow
- Filtering and pagination
- Aggregate reporting endpoint
- Structured JSON logging
- Request ID middleware
- Docker Compose development environment
- Automated tests with pytest
- Ruff formatting and linting
- GitHub Actions CI workflow

---

## Architecture

For a more detailed architecture breakdown, see [docs/architecture.md](docs/architecture.md).

```text
Client
  |
  | uploads .txt file
  v
FastAPI API
  |
  | creates job record
  v
PostgreSQL
  |
  | queues background task
  v
Redis
  |
  | consumed by
  v
Celery Worker
  |
  | processes document
  v
PostgreSQL
  |
  | stores status and result
  v
Client checks job status
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| API framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Queue broker | Redis |
| Background worker | Celery |
| Testing | pytest |
| Linting/formatting | Ruff |
| Containers | Docker / Docker Compose |
| CI | GitHub Actions |

---

## Features

### Document Upload

Users can upload `.txt` files through the API.

```http
POST /jobs/upload
```

The API saves the file, creates a database record, and queues a background job.

---

### Background Job Processing

The Celery worker processes uploaded documents and calculates:

- Character count
- Word count
- Line count

Successful jobs are marked as:

```text
COMPLETED
```

Failed jobs are marked as:

```text
FAILED
```

---

### Job Status Tracking

Each job tracks:

- Job ID
- Original filename
- Stored file path
- Status
- Attempt count
- Maximum attempts
- Result JSON
- Error message
- Created timestamp
- Updated timestamp

Supported statuses:

```text
QUEUED
PROCESSING
COMPLETED
FAILED
```

---

### Manual Retry Workflow

Failed jobs can be retried manually:

```http
POST /jobs/{job_id}/retry
```

Retry rules:

- Only failed jobs can be retried.
- Jobs cannot exceed the configured maximum retry count.
- Retried jobs return to `QUEUED` status.

---

### Filtering and Pagination

Jobs can be filtered by status:

```http
GET /jobs/?status=COMPLETED
```

Pagination is supported:

```http
GET /jobs/?limit=10&offset=0
```

---

### Status Summary Report

The API exposes a report endpoint that returns job counts by status:

```http
GET /jobs/reports/status-summary
```

Example response:

```json
{
  "total": 3,
  "by_status": [
    {
      "status": "COMPLETED",
      "count": 2
    },
    {
      "status": "FAILED",
      "count": 1
    }
  ]
}
```

---

### Request IDs and Structured Logging

Each API request receives an `X-Request-ID` response header.

If the client provides a request ID, the API preserves it:

```http
X-Request-ID: manual-test-001
```

Logs are emitted in structured JSON format and include fields such as:

- Timestamp
- Log level
- Logger name
- Message
- Request ID
- HTTP method
- Request path
- Status code
- Duration
- Job ID
- Job status
- Attempt count

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/jobs/upload` | Upload a `.txt` document and create a job |
| GET | `/jobs/` | List jobs with filtering and pagination |
| GET | `/jobs/{job_id}` | Get one job by ID |
| POST | `/jobs/{job_id}/retry` | Retry a failed job |
| GET | `/jobs/reports/status-summary` | Get job counts by status |

---

## Running the Project Locally

### Prerequisites

You need:

- Docker Desktop
- Docker Compose
- Git

---

### Start the Application

```powershell
docker compose up --build
```

The API will be available at:

```text
http://localhost:8000
```

Interactive API docs:

```text
http://localhost:8000/docs
```

---

### Run Database Migrations

If starting from a fresh database:

```powershell
docker compose run --rm api alembic upgrade head
```

---

## Manual API Testing

Create a sample text file:

```powershell
@"
This is a sample document.
The worker should count the words, lines, and characters.
"@ | Set-Content sample.txt
```

Upload it:

```powershell
curl.exe -F "file=@sample.txt" http://localhost:8000/jobs/upload
```

List jobs:

```powershell
curl.exe http://localhost:8000/jobs/
```

Filter completed jobs:

```powershell
curl.exe "http://localhost:8000/jobs/?status=COMPLETED&limit=10&offset=0"
```

Get the status summary:

```powershell
curl.exe http://localhost:8000/jobs/reports/status-summary
```

Check request ID behavior:

```powershell
curl.exe -i -H "X-Request-ID: manual-test-001" http://localhost:8000/health
```

---

## Running Tests

Run the full test suite:

```powershell
docker compose run --rm test pytest -v
```

Expected result:

```text
16 passed
```

For a complete demo command list, see [docs/demo-commands.md](docs/demo-commands.md).

---

## Linting and Formatting

Format code with Ruff:

```powershell
docker compose run --rm test ruff format app tests
```

Check lint rules:

```powershell
docker compose run --rm test ruff check app tests
```

Run both before committing:

```powershell
docker compose run --rm test ruff format --check app tests
docker compose run --rm test ruff check app tests
docker compose run --rm test pytest -v
```

---

## GitHub Actions CI

This project includes a GitHub Actions workflow that runs:

- Ruff format check
- Ruff lint check
- pytest test suite

The workflow runs on:

- Pushes to `main`
- Pull requests

---

## Project Structure

```text
document-job-api/
├── app/
│   ├── __init__.py
│   ├── context.py
│   ├── database.py
│   ├── logging_config.py
│   ├── main.py
│   ├── middleware.py
│   ├── models.py
│   ├── schemas.py
│   ├── tasks.py
│   └── routers/
│       ├── __init__.py
│       └── jobs.py
├── migrations/
│   ├── env.py
│   └── versions/
├── storage/
│   └── .gitkeep
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_jobs_api.py
│   ├── test_request_id.py
│   └── test_tasks.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── .dockerignore
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── README.md
└── requirements.txt
```

---

## Design Decisions

### Why FastAPI?

FastAPI provides a clean way to build typed Python APIs with automatic OpenAPI documentation.

### Why Celery and Redis?

The project uses Celery with Redis to separate API request handling from slower background document processing.

### Why PostgreSQL?

PostgreSQL provides durable relational storage for job metadata, status tracking, retry counts, and processing results.

### Why Alembic?

Alembic tracks schema changes through versioned migrations instead of relying on automatic table creation at application startup.

### Why Docker Compose?

Docker Compose makes it easy to run the full backend stack locally, including the API, database, Redis queue, worker, and test database.

---

## Screenshots

### Swagger UI

![Swagger UI](docs/screenshots/swagger-ui.png)

### Upload Response

![Upload response](docs/screenshots/upload-response.png)

### Completed Job Result

![Completed job result](docs/screenshots/job-list-completed.png)

### Status Summary Report

![Status summary](docs/screenshots/status-summary.png)

### Test Output

![Test output](docs/screenshots/test-output.png)

### Ruff Output

![Ruff output](docs/screenshots/ruff-output.png)

---

## Future Improvements

Possible next features:

- User authentication
- Role-based permissions
- File size limits
- Support for PDF and DOCX parsing
- Automatic retry with exponential backoff
- Dead-letter queue behavior
- Prometheus metrics endpoint
- Admin dashboard
- Cloud deployment
- S3-compatible object storage
- API rate limiting

---

## License

This project is currently provided for portfolio and educational purposes.