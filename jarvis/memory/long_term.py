import json
import logging
import sqlite3
import time
from pathlib import Path

from jarvis.core.config import Config

log = logging.getLogger(__name__)


class LongTermMemory:
    def __init__(self, config: Config):
        self.config = config
        db_path = config.get("memory.long_term.db_path", "data/jarvis.db")
        self._db_path = Path(config.project_root) / db_path
        self._chromadb_path = config.get("memory.long_term.chromadb_path", "data/chromadb")
        self._top_k = config.get("memory.long_term.top_k", 5)
        self._conn = None
        self._collection = None

    def initialize(self):
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                user_text TEXT,
                assistant_text TEXT
            )
        """)
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at REAL
            )
        """)
        self._conn.commit()

        try:
            import chromadb
            chroma_path = Path(self.config.project_root) / self._chromadb_path
            chroma_path.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(path=str(chroma_path))
            self._collection = client.get_or_create_collection(
                name="jarvis_memory",
                metadata={"hnsw:space": "cosine"},
            )
            log.info("ChromaDB initialized at %s", chroma_path)
        except Exception:
            log.warning("ChromaDB not available, semantic search disabled")

    def store_interaction(self, user_text: str, assistant_text: str):
        ts = time.time()
        self._conn.execute(
            "INSERT INTO interactions (timestamp, user_text, assistant_text) VALUES (?, ?, ?)",
            (ts, user_text, assistant_text),
        )
        self._conn.commit()

        if self._collection is not None:
            try:
                doc = f"User: {user_text}\nAssistant: {assistant_text}"
                self._collection.add(
                    documents=[doc],
                    ids=[f"int_{int(ts * 1000)}"],
                    metadatas=[{"timestamp": ts}],
                )
            except Exception:
                log.exception("Failed to store in ChromaDB")

    def search(self, query: str) -> list[str]:
        if self._collection is None or self._collection.count() == 0:
            return self._search_sqlite(query)

        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=self._top_k,
            )
            return results["documents"][0] if results["documents"] else []
        except Exception:
            log.exception("ChromaDB search failed")
            return self._search_sqlite(query)

    def _search_sqlite(self, query: str) -> list[str]:
        cursor = self._conn.execute(
            "SELECT user_text, assistant_text FROM interactions ORDER BY timestamp DESC LIMIT ?",
            (self._top_k,),
        )
        return [f"User: {row[0]}\nAssistant: {row[1]}" for row in cursor.fetchall()]

    def set_preference(self, key: str, value):
        self._conn.execute(
            "INSERT OR REPLACE INTO preferences (key, value, updated_at) VALUES (?, ?, ?)",
            (key, json.dumps(value), time.time()),
        )
        self._conn.commit()

    def get_preference(self, key: str, default=None):
        cursor = self._conn.execute("SELECT value FROM preferences WHERE key = ?", (key,))
        row = cursor.fetchone()
        return json.loads(row[0]) if row else default

    def get_recent_interactions(self, limit: int = 10) -> list[dict]:
        cursor = self._conn.execute(
            "SELECT timestamp, user_text, assistant_text FROM interactions ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        )
        return [
            {"timestamp": row[0], "user": row[1], "assistant": row[2]}
            for row in cursor.fetchall()
        ]
