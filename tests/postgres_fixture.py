import os
from unittest import SkipTest
from uuid import uuid4

from psycopg import connect, sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo


def isolated_dsn(test):
    base_dsn = os.getenv("TEST_DATABASE_URL", "").strip()
    if not base_dsn:
        raise SkipTest("Set TEST_DATABASE_URL to run PostgreSQL integration tests")

    schema = f"micropilot_test_{uuid4().hex}"
    with connect(base_dsn, connect_timeout=3) as db:
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))

    def drop_schema():
        with connect(base_dsn, connect_timeout=3) as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

    test.addCleanup(drop_schema)
    options = conninfo_to_dict(base_dsn).get("options", "")
    return make_conninfo(base_dsn, options=f"{options} -c search_path={schema}".strip())
