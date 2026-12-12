"""Import an existing Micropilot SQLite database into PostgreSQL."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from psycopg.types.json import Jsonb

from pilot_store import PilotStore


def migrate(source_path, store):
    uri = f"{Path(source_path).resolve(strict=True).as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as source, store.connect() as target:
        source.row_factory = sqlite3.Row
        source.execute("BEGIN")
        profiles = source.execute("SELECT * FROM profiles ORDER BY rowid")
        with target.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO profiles (id, owner, name, kind, description, skills, portfolio, url, passed_testing_demo)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING""",
                ((row["id"], row["owner"], row["name"], row["kind"], row["description"],
                  Jsonb(json.loads(row["skills"])), row["portfolio"], row["url"],
                  "passed_testing_demo" in row.keys() and bool(row["passed_testing_demo"])) for row in profiles),
            )
            profile_count = cursor.rowcount
            pilots = source.execute(
                """SELECT id, owner, request_id, contractor, company, email, brief, metric,
                          direction, target, result, report, status FROM pilots ORDER BY rowid""",
            )
            cursor.executemany(
                """INSERT INTO pilots (id, owner, request_id, contractor, company, email, brief, metric,
                                       direction, target, result, report, status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING""",
                map(tuple, pilots),
            )
            return profile_count, cursor.rowcount


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    profiles, pilots = migrate(args.source, PilotStore())
    print(f"Imported profiles: {profiles}, pilots: {pilots}")
