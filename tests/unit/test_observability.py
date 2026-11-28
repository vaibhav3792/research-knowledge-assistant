
import logging

import pytest

from app.core import observability


def test_observe_operation_logs_success(caplog):
    with caplog.at_level(logging.INFO, logger="app.core.observability"):
        with observability.observe_operation("test_operation") as metrics:
            metrics["result_count"] = 3

    assert len(caplog.records) == 1

    record = caplog.records[0]
    assert record.levelno == logging.INFO
    assert "test_operation" in record.getMessage()
    assert "success" in record.getMessage()
    assert "result_count" in record.getMessage()


def test_observe_operation_logs_failure_and_reraises(caplog):
    with caplog.at_level(logging.WARNING, logger="app.core.observability"):
        with pytest.raises(ValueError):
            with observability.observe_operation("test_operation"):
                raise ValueError("sensitive input must not be logged")

    assert len(caplog.records) == 1

    record = caplog.records[0]
    assert record.levelno == logging.WARNING
    assert "test_operation" in record.getMessage()
    assert "ValueError" in record.getMessage()
    assert "sensitive input" not in record.getMessage()


def test_observe_operation_includes_request_id(caplog):
    token = observability.set_request_id("test-request-123")

    try:
        with caplog.at_level(logging.INFO, logger="app.core.observability"):
            with observability.observe_operation("test_operation"):
                pass
    finally:
        observability.reset_request_id(token)

    assert "test-request-123" in caplog.records[0].getMessage()


def test_request_id_is_reset():
    assert observability.get_request_id() is None

    token = observability.set_request_id("temporary-id")

    assert observability.get_request_id() == "temporary-id"

    observability.reset_request_id(token)

    assert observability.get_request_id() is None


def test_observe_operation_records_duration(monkeypatch, caplog):
    timestamps = iter([10.0, 10.025])

    monkeypatch.setattr(
        observability,
        "perf_counter",
        lambda: next(timestamps),
    )

    with caplog.at_level(logging.INFO, logger="app.core.observability"):
        with observability.observe_operation("timed_operation"):
            pass

    assert "duration_ms" in caplog.records[0].getMessage()
    assert "25.0" in caplog.records[0].getMessage()
