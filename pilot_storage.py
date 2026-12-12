import json
import re
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path


WORKSPACE_CODE = re.compile(r"[A-Za-z0-9_-]{32}")


class StaleWorkspace(Exception):
    pass


class WorkspaceStore:
    """One transactional document per private demo. No cross-workspace queries."""

    def __init__(self, dsn="", local_path=".micropilot/demo.sqlite3"):
        self.dsn = dsn
        self.local_path = Path(local_path)
        self.placeholder = "%s" if dsn else "?"
        self.initialize()

    @contextmanager
    def connect(self):
        if self.dsn:
            import psycopg

            with psycopg.connect(self.dsn, connect_timeout=5) as connection:
                yield connection
        else:
            self.local_path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.local_path)
            try:
                with connection:
                    yield connection
            finally:
                connection.close()

    def initialize(self):
        document_type = "JSONB" if self.dsn else "TEXT"
        with self.connect() as connection:
            connection.execute(f"""
                CREATE TABLE IF NOT EXISTS micropilot_workspaces (
                    id TEXT PRIMARY KEY,
                    version INTEGER NOT NULL,
                    document {document_type} NOT NULL
                )
            """)

    def encode(self, document):
        if self.dsn:
            from psycopg.types.json import Jsonb

            return Jsonb(document)
        return json.dumps(document, ensure_ascii=False)

    def create(self):
        code = secrets.token_urlsafe(24)
        document = {
            "profiles": {}, "verification": {}, "evidence": {}, "skill_tests": {},
            "cases": {}, "team": [], "task": {}, "offers": {}, "pilot": {},
        }
        token = self.placeholder
        with self.connect() as connection:
            connection.execute(
                f"INSERT INTO micropilot_workspaces (id, version, document) VALUES ({token}, 0, {token})",
                (code, self.encode(document)),
            )
        return code

    def load(self, code):
        if not WORKSPACE_CODE.fullmatch(code):
            return None
        with self.connect() as connection:
            row = connection.execute(
                f"SELECT version, document FROM micropilot_workspaces WHERE id = {self.placeholder}",
                (code,),
            ).fetchone()
        if row is None:
            return None
        version, document = row
        return version, document if self.dsn else json.loads(document)

    def save(self, code, version, document):
        token = self.placeholder
        with self.connect() as connection:
            result = connection.execute(
                f"""UPDATE micropilot_workspaces SET version = version + 1, document = {token}
                WHERE id = {token} AND version = {token}""",
                (self.encode(document), code, version),
            )
            if result.rowcount != 1:
                raise StaleWorkspace
