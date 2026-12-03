"""Build, test and publish the candidate from this checkout in one command."""
import argparse
import json
import os
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path

import psycopg

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://de:de@localhost:5432/bikes")
MODEL = "model.bikes.daily_rain"
REQUIRED_TESTS = {
    "test.bikes.not_null_daily_rain_obs_date.ee877bfc8c",
    "test.bikes.not_null_daily_rain_rain_mm.975651d763",
}
EXERCISE_TESTS = {
    "test.bikes.unique_daily_rain_obs_date.94fb1e0964",
    "test.bikes.rain_not_negative",
}


class PublicationBlocked(Exception):
    pass


def build_and_check(target, expected_tests):
    # A new target directory cannot contain results from a previous build.
    with subprocess.Popen(
        ["dbt", "build", "--profiles-dir", ".", "--target-path", str(target),
         "--log-format", "json", "--no-use-colors"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    ) as proc:
        invocation_ids = set()
        for line in proc.stdout:
            try:
                info = json.loads(line)["info"]
                invocation_ids.add(info["invocation_id"])
                print(info["msg"], flush=True)
            except (ValueError, KeyError):
                print(line, end="", flush=True)
        exit_code = proc.wait()

    result_path = target / "run_results.json"
    if exit_code != 0 and not result_path.is_file():
        raise PublicationBlocked(f"current dbt build exited {exit_code} without results")
    artifact = json.loads(result_path.read_text())
    invocation_id = artifact["metadata"]["invocation_id"]
    if not invocation_id or invocation_ids != {invocation_id}:
        raise PublicationBlocked("results do not match the current dbt invocation")
    check_results(artifact["results"], expected_tests, exit_code)


def check_results(results, expected_tests, exit_code):
    statuses = {result["unique_id"]: result["status"] for result in results}
    blocked = {node for node, status in statuses.items() if status not in {"success", "pass"}}
    blocked.update(test for test in expected_tests if statuses.get(test) != "pass")
    if statuses.get(MODEL) != "success":
        blocked.add(MODEL)
    for node in sorted(blocked):
        print(f"BLOCKED by: {node}")
    if blocked or exit_code != 0:
        raise PublicationBlocked("current build did not produce a passing model and required tests")


def publish(conn):
    # Lock the candidate for the count and copy in this transaction.
    conn.execute("LOCK TABLE candidate.daily_rain IN SHARE MODE")
    row_count = conn.execute("SELECT count(*) FROM candidate.daily_rain").fetchone()[0]
    if row_count == 0:
        raise PublicationBlocked("candidate is empty")
    conn.execute("DELETE FROM reporting.daily_rain")
    conn.execute("INSERT INTO reporting.daily_rain SELECT * FROM candidate.daily_rain")
    result = conn.execute(
        "UPDATE reporting.publish_status SET published_at = now(), row_count = %s "
        "WHERE report = 'daily_rain'", (row_count,),
    )
    if result.rowcount != 1:
        raise PublicationBlocked(f"expected one publish_status row, updated {result.rowcount}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="classroom only: omit the exercise tests from the required list")
    args = parser.parse_args()
    expected_tests = REQUIRED_TESTS if args.baseline else REQUIRED_TESTS | EXERCISE_TESTS
    if args.baseline:
        print("Classroom baseline: exercise tests are not required.", flush=True)
    try:
        with TemporaryDirectory(prefix="dbt-gate-") as tmp:
            build_and_check(Path(tmp), expected_tests)
        # Any error inside this block rolls back rows and status together.
        with psycopg.connect(DATABASE_URL) as conn:
            publish(conn)
    except (PublicationBlocked, OSError, ValueError, KeyError, psycopg.Error) as err:
        print(f"Reason: {err}")
        print("Publication blocked. The trusted report was not changed.")
        return 1
    print("Published. Trusted report and publish_status updated together.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
