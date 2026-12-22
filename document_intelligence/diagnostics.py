"""Failure logging that never includes messages, document text or credentials."""

import json
import logging
import traceback
from pathlib import Path

LOGGER = logging.getLogger("docint.errors")


def log_failure(component: str, error: BaseException, **context: str) -> None:
    """Log the error type and source line only; messages may quote user content."""
    frames = traceback.extract_tb(error.__traceback__)
    where = f"{Path(frames[-1].filename).name}:{frames[-1].lineno}" if frames else None
    LOGGER.error(
        "%s",
        json.dumps(
            {
                "event": "failure",
                "component": component,
                **context,
                "error": type(error).__name__,
                "at": where,
            },
            separators=(",", ":"),
        ),
    )
