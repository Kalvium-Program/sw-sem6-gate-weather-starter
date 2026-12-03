# dbt practice: block untrusted data before publication, daily rain (mentor demo)

Needs Docker Desktop (with Compose), Python 3.12 (the course pins 3.12; see `.python-version`) and Git. Everything runs on your laptop.

```bash
docker compose up -d --wait          # PostgreSQL 16; raw data and the trusted report already loaded
python3.12 -m venv .venv          # Windows: py -3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DBT_PROFILES_DIR=.            # Windows PowerShell: $env:DBT_PROFILES_DIR="."
export DATABASE_URL=postgresql://de:de@localhost:5432/bikes
dbt debug                            # should end with "All checks passed!"
```

Two places hold the report:

- `candidate.daily_rain`: tonight's version, built by `dbt build`. Nobody reads it.
- `reporting.daily_rain`: the **trusted** version the dashboard reads. Only `publish.py` writes to it, and only if every dbt test passed.

Tonight's run:

```bash
docker compose exec db psql -U de -d bikes -f /raw/check.sql       # the trusted report now
docker compose exec db psql -U de -d bikes -f /raw/bad_batch.sql   # tonight's delivery arrives
dbt build                                                          # build the candidate and run tests
python publish_now.py                                               # classroom-only example: no gate
docker compose exec db psql -U de -d bikes -f /raw/check.sql
```

After the classroom baseline, reset the disposable lab database with the commands below. Follow the worked lesson to add the `obs_date` uniqueness test and `tests/rain_not_negative.sql`. Load the same bad batch and run `python publish.py`; both tests should fail and publication should stop. Keep those tests in place for the clean run.

When the source sends a clean file:

```bash
docker compose exec db psql -U de -d bikes -f /raw/fixed_batch.sql
python publish.py
docker compose exec db psql -U de -d bikes -f /raw/check.sql
```

Start again from fresh data: `docker compose down -v`, then `docker compose up -d --wait`.

`python publish.py` runs its own dbt build in a fresh target directory. The gate requires the current invocation's passing model and explicit test IDs, a nonempty candidate, and exactly one status row. Run the lab serially and use the same disposable database in the dbt profile and `DATABASE_URL`. A dashboard needing matching rows and status should read both in one statement or a `REPEATABLE READ` transaction.
