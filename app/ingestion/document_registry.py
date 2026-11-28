
import sqlite3
from pathlib import Path

from app.core.config import settings


class DocumentRegistry:
    """Persist successfully ingested document identities using SQLite."""

    def __init__(
        self,
        database_path: str | Path | None = None,
    ) -> None:
        self.database_path = Path(
            database_path or settings.database_path
        )

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(
            self.database_path,
            timeout=30,
        )

    def _initialize_database(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS document_registry (
                    document_id TEXT PRIMARY KEY,
                    registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    @staticmethod
    def _validate_document_id(document_id: str) -> None:
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string.")

    def is_registered(self, document_id: str) -> bool:
        """Check whether a document has been registered."""

        self._validate_document_id(document_id)

        with self._connect() as connection:
            result = connection.execute(
                """
                SELECT 1
                FROM document_registry
                WHERE document_id = ?
                LIMIT 1
                """,
                (document_id,),
            ).fetchone()

        return result is not None

    def register(self, document_id: str) -> bool:
        """
        Register a document identity.

        Returns True if newly registered, False if already present.
        INSERT OR IGNORE makes duplicate registration atomic.
        """

        self._validate_document_id(document_id)

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO document_registry (document_id)
                VALUES (?)
                """,
                (document_id,),
            )

        return cursor.rowcount == 1
