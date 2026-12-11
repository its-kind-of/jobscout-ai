import sqlite3
import json
import hashlib

from pathlib import Path
from datetime import datetime, timezone


BASE = Path(__file__).resolve().parent.parent

DB_PATH = BASE / "database" / "jobscout.db"


class JobCache:
    def __init__(self, db_path=DB_PATH):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.initialize()

    def initialize(self):

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS job_cache (
                    cache_key TEXT PRIMARY KEY,
                    job_url TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    extraction_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_job_url
                ON job_cache(job_url)
            """)

    @staticmethod
    def generate_key(job: dict, model_id: str, prompt: str, schema: dict) -> str:

        payload = {
            "title": job["title"],
            "description": job["description"],
            "model": model_id,
            "prompt": prompt,
            "schema": schema,
        }

        serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)

        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def get(self, cache_key: str):

        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT extraction_json
                FROM job_cache
                WHERE cache_key = ?
                """,
                (cache_key,),
            ).fetchone()

        if row is None:
            return None

        return json.loads(row[0])

    def save(self, cache_key: str, job_url: str, model_id: str, extraction: dict):

        created_at = datetime.now(timezone.utc).isoformat()

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO job_cache (
                    cache_key,
                    job_url,
                    model_id,
                    extraction_json,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    cache_key,
                    job_url,
                    model_id,
                    json.dumps(extraction, ensure_ascii=False),
                    created_at,
                ),
            )

    def count(self) -> int:

        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM job_cache").fetchone()

        return row[0]

    def delete(self, cache_key: str):

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM job_cache WHERE cache_key = ?", (cache_key,))
