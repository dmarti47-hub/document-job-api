# Architecture

The Document Job API uses a queue-based backend architecture. API requests return quickly while longer document-processing work runs asynchronously in a background worker.

## System Flow

```mermaid
flowchart TD
    A[Client] -->|Upload .txt file| B[FastAPI API]
    B -->|Save file metadata| C[(PostgreSQL)]
    B -->|Queue background task| D[(Redis)]
    D -->|Consume task| E[Celery Worker]
    E -->|Read uploaded file| F[Storage Volume]
    E -->|Update job status and result| C
    A -->|Poll job status| B
    B -->|Return job result| A
```

## Job Lifecycle

```mermaid
stateDiagram-v2
    [*] --> QUEUED
    QUEUED --> PROCESSING
    PROCESSING --> COMPLETED
    PROCESSING --> FAILED
    FAILED --> QUEUED: manual retry
    COMPLETED --> [*]
```

## Runtime Containers

```mermaid
flowchart LR
    API[api container<br/>FastAPI + Uvicorn]
    DB[(db container<br/>PostgreSQL)]
    REDIS[(redis container<br/>Redis)]
    WORKER[worker container<br/>Celery]
    TEST[test container<br/>pytest + ruff]

    API --> DB
    API --> REDIS
    WORKER --> REDIS
    WORKER --> DB
    TEST --> DB
    TEST --> REDIS
```

## Main Components

| Component | Responsibility |
|---|---|
| FastAPI API | Handles HTTP requests, uploads files, creates jobs, exposes job status endpoints |
| PostgreSQL | Stores job metadata, status, retry counts, results, and error messages |
| Redis | Acts as the Celery broker for background tasks |
| Celery Worker | Processes uploaded documents outside the request/response cycle |
| Docker Compose | Runs the API, worker, database, Redis, and test database locally |
| Alembic | Manages versioned database schema migrations |
| pytest | Tests API behavior and worker processing logic |
| Ruff | Enforces formatting, import order, and linting rules |

## Why This Architecture Matters

This project demonstrates a common backend pattern: separating immediate API work from slower background processing.

Instead of forcing the user to wait while a document is processed, the API creates a job record, queues the work, and returns a job ID. The client can then check the job status later.

This pattern is useful for:

- File processing
- Email/report generation
- Data imports
- Image processing
- Machine learning inference jobs
- Long-running analytics tasks
- ETL pipelines