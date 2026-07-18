import json
import logging
from datetime import UTC, datetime
from typing import Any

from app.context import request_id_context


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_data: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", request_id_context.get()),
            "module": record.module,
            "line": record.lineno,
        }

        extra_fields = [
            "method",
            "path",
            "status_code",
            "duration_ms",
            "job_id",
            "job_status",
            "document_filename",
            "attempt_count",
        ]

        for field in extra_fields:
            value = getattr(record, field, None)

            if value is not None:
                log_data[field] = value

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def configure_logging() -> None:
    root_logger = logging.getLogger()

    if getattr(root_logger, "_document_jobs_configured", False):
        return

    root_logger.handlers.clear()

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())

    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)

    root_logger._document_jobs_configured = True
