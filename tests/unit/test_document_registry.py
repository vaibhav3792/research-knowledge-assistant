
from app.ingestion.document_registry import DocumentRegistry


def test_new_document_is_registered(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    result = registry.register("document_123")

    assert result is True
    assert registry.is_registered("document_123") is True


def test_duplicate_document_is_not_registered_again(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    assert registry.register("document_123") is True
    assert registry.register("document_123") is False


def test_different_documents_are_registered_independently(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    assert registry.register("document_123") is True
    assert registry.register("document_456") is True

    assert registry.is_registered("document_123") is True
    assert registry.is_registered("document_456") is True


def test_unregistered_document_returns_false(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    assert registry.is_registered("unknown_document") is False


def test_separate_registries_share_persistent_state(tmp_path):
    database_path = tmp_path / "registry.db"

    first_registry = DocumentRegistry(database_path)
    second_registry = DocumentRegistry(database_path)

    first_registry.register("document_123")

    assert first_registry.is_registered("document_123") is True
    assert second_registry.is_registered("document_123") is True


def test_registry_persists_after_reopening(tmp_path):
    database_path = tmp_path / "registry.db"

    first_registry = DocumentRegistry(database_path)
    first_registry.register("document_123")

    reopened_registry = DocumentRegistry(database_path)

    assert reopened_registry.is_registered("document_123") is True


def test_separate_database_files_have_independent_state(tmp_path):
    first_registry = DocumentRegistry(tmp_path / "first.db")
    second_registry = DocumentRegistry(tmp_path / "second.db")

    first_registry.register("document_123")

    assert first_registry.is_registered("document_123") is True
    assert second_registry.is_registered("document_123") is False


def test_empty_document_id_is_rejected(tmp_path):
    registry = DocumentRegistry(tmp_path / "registry.db")

    import pytest

    with pytest.raises(ValueError):
        registry.register("")

    with pytest.raises(ValueError):
        registry.is_registered("   ")
