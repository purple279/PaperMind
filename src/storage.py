import json
import sqlite3
from pathlib import Path
from uuid import uuid4

class AppStorage:
    def __init__(self, database_path="data/papermind.db"):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self):
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    document_name TEXT UNIQUE NOT NULL,
                    display_name TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    pdf_path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    selected_document TEXT,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    citations TEXT NOT NULL DEFAULT '[]',
                    verification TEXT NOT NULL DEFAULT '{}',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation_timestamp
                ON messages(conversation_id, timestamp);
                """
            )

    def upsert_document(self, document_id, document_name, display_name, chunk_count, pdf_path):
        now = "2026-12-14T00:00:00Z"
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO documents
                (document_id, document_name, display_name, chunk_count, pdf_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_name) DO UPDATE SET
                    document_id=excluded.document_id,
                    display_name=excluded.display_name,
                    chunk_count=excluded.chunk_count,
                    pdf_path=excluded.pdf_path,
                    updated_at=excluded.updated_at
                """,
                (document_id, document_name, display_name, chunk_count, str(pdf_path), now, now),
            )

    def list_documents(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM documents ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_document_by_name(self, document_name):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE document_name=?",
                (document_name,),
            ).fetchone()
        return dict(row) if row else None

    def delete_document(self, document_name):
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM documents WHERE document_name=?",
                (document_name,),
            )

    def create_conversation(self, title="New conversation", selected_document=None, metadata=None):
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        conversation_id = uuid4().hex
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO conversations
                (id, title, selected_document, metadata, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    title,
                    selected_document,
                    json.dumps(metadata or {}),
                    now,
                    now,
                ),
            )
        return conversation_id

    def list_conversations(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_conversation(self, conversation_id):
        with self._connect() as connection:
            conversation = connection.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if not conversation:
                return None
            messages = connection.execute(
                """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY timestamp ASC
                """,
                (conversation_id,),
            ).fetchall()
        result = dict(conversation)
        result["metadata"] = json.loads(result["metadata"] or "{}")
        result["messages"] = []
        for row in messages:
            message = dict(row)
            message["citations"] = json.loads(message["citations"] or "[]")
            message["verification"] = json.loads(message["verification"] or "{}")
            result["messages"].append(message)
        return result

    def touch_conversation(self, conversation_id, title=None, selected_document=None):
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._connect() as connection:
            if title:
                connection.execute(
                    "UPDATE conversations SET title=?, updated_at=? WHERE id=?",
                    (title, now, conversation_id),
                )
            else:
                connection.execute(
                    "UPDATE conversations SET updated_at=? WHERE id=?",
                    (now, conversation_id),
                )
            if selected_document is not None:
                connection.execute(
                    "UPDATE conversations SET selected_document=? WHERE id=?",
                    (selected_document, conversation_id),
                )

    def add_message(self, conversation_id, role, content, citations=None, verification=None):
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        message_id = uuid4().hex
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO messages
                (id, conversation_id, role, content, citations, verification, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    conversation_id,
                    role,
                    content,
                    json.dumps(citations or []),
                    json.dumps(verification or {}),
                    now,
                ),
            )
        return message_id

    def delete_conversation(self, conversation_id):
        with self._connect() as connection:
            connection.execute("DELETE FROM messages WHERE conversation_id=?", (conversation_id,))
            connection.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))
