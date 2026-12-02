"""The OLD way: copy the candidate straight into the trusted report. No checks.

Run after `dbt build`:  python publish_now.py
"""
import os

import psycopg

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://de:de@localhost:5432/bikes")

with psycopg.connect(DATABASE_URL) as conn:
    conn.execute("DELETE FROM reporting.daily_rain")
    conn.execute("INSERT INTO reporting.daily_rain SELECT * FROM candidate.daily_rain")
    conn.execute(
        "UPDATE reporting.publish_status "
        "SET published_at = now(), row_count = (SELECT count(*) FROM reporting.daily_rain) "
        "WHERE report = 'daily_rain'"
    )
print("Published.")
