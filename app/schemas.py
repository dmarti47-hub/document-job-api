from datetime import datetime
from typing import Any

from pydantic import BaseModel


class DocumentJobRead(BaseModel):
    id: str
    original_filename: str
    status: str
    attempt_count: int
    max_attempts: int
    result_json: dict[str, Any] | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
    }


class JobStatusCount(BaseModel):
    status: str
    count: int


class JobStatusSummary(BaseModel):
    total: int
    by_status: list[JobStatusCount]
