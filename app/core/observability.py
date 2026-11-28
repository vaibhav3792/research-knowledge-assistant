
import logging
from contextlib import contextmanager
from contextvars import ContextVar, Token
from time import perf_counter
from typing import Iterator


logger = logging.getLogger(__name__)

_request_id: ContextVar[str | None] = ContextVar(
    "request_id",
    default=None,
)


def set_request_id(request_id: str) -> Token:
    """Set the request ID for the current execution context."""
    return _request_id.set(request_id)


def reset_request_id(token: Token) -> None:
    """Restore the previous request ID."""
    _request_id.reset(token)


def get_request_id() -> str | None:
    """Return the request ID for the current execution context."""
    return _request_id.get()


@contextmanager
def observe_operation(operation: str) -> Iterator[dict]:
    """Measure an operation and log its outcome without logging input data."""
    started_at = perf_counter()
    metrics: dict = {}
    outcome = "success"
    error_type = None

    try:
        yield metrics
    except Exception as exc:
        outcome = "error"
        error_type = type(exc).__name__
        raise
    finally:
        duration_ms = (perf_counter() - started_at) * 1000

        log_fields = {
            "operation": operation,
            "request_id": get_request_id(),
            "duration_ms": round(duration_ms, 2),
            "outcome": outcome,
            **metrics,
        }

        if error_type is not None:
            log_fields["error_type"] = error_type

        log_message = "operation_metrics %s"

        if outcome == "error":
            logger.warning(log_message, log_fields)
        else:
            logger.info(log_message, log_fields)
