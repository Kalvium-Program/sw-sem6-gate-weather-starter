"""Publish the candidate to the trusted reporting table, only if every dbt test passed.

Run after `dbt build`:  python publish.py
"""
import json
import os
import sys

import psycopg

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://de:de@localhost:5432/bikes")
RESULTS = "target/run_results.json"


def all_tests_passed():
    with open(RESULTS) as f:
        results = json.load(f)["results"]
    failed = [r["unique_id"] for r in results if r["status"] not in ("success", "pass")]
    for name in failed:
        print(f"BLOCKED by: {name}")
    return not failed


if __name__ == "__main__":
    if not all_tests_passed():
        print("Publication blocked. The trusted report was not changed.")
        sys.exit(1)

    with psycopg.connect(DATABASE_URL) as conn:  # one transaction: rows and status together
        conn.execute("DELETE FROM reporting.daily_rain")
        conn.execute("INSERT INTO reporting.daily_rain SELECT * FROM candidate.daily_rain")
        conn.execute(
            "UPDATE reporting.publish_status "
            "SET published_at = now(), row_count = (SELECT count(*) FROM reporting.daily_rain) "
            "WHERE report = 'daily_rain'"
        )
    print("Published. Trusted report and publish_status updated together.")
