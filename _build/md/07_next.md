# Part 6 · From script to engineering

You can now build a correct pipeline. This part is about the things that separate "a script that works" from "something a team can rely on" — roughly in the order they start to matter.

## 6.1 Tests: the cheapest insurance you can buy

A test is a tiny piece of code that calls your function with a known input and asserts the output. It runs in milliseconds and tells you the moment you break something.

The reason `transform()` in Part 5 takes DataFrames and returns DataFrames — no file paths, no database, no clock — is that this makes it testable.

```bash
pip install pytest
```

`test_pipeline.py` next to `pipeline.py`:

```python
import sqlite3

import pandas as pd
import pytest

from pipeline import load, transform


def frame(**overrides):
    base = {
        "order_id": ["1"],
        "cust_id": ["C1"],
        "order_date": ["2026-01-01"],
        "amount": ["10.00"],
        "currency": ["GBP"],
    }
    base.update(overrides)
    # broadcast one-value columns so a two-row frame is possible
    n = max(len(v) for v in base.values())
    base = {k: v * n if len(v) == 1 else v for k, v in base.items()}
    return pd.DataFrame(base, dtype="string")


CUSTOMERS = pd.DataFrame({"customer_id": ["C1"], "country": ["UK"]}, dtype="string")


def loadable_rows():
    """Two rows already shaped like transform()'s output."""
    return pd.DataFrame(
        {
            "order_id": ["1", "2"],
            "customer_id": ["C1", "C1"],
            "country": ["UK", "UK"],
            "order_date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "amount": [10.0, 11.0],
        }
    )


def stored_ids(db_path):
    """Read the warehouse the way a colleague would: a plain SELECT."""
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT order_id FROM fact_orders").fetchall()
    finally:
        conn.close()
    return {row[0] for row in rows}


def test_valid_row_is_cleaned():
    clean, rejects = transform(frame(amount=[" 1,200.50 "]), CUSTOMERS)
    assert len(rejects) == 0
    assert clean.iloc[0]["amount"] == 1200.5
    assert clean.iloc[0]["country"] == "UK"


def test_bad_amount_is_rejected():
    clean, rejects = transform(frame(amount=["abc"]), CUSTOMERS)
    assert len(clean) == 0
    assert rejects.iloc[0]["reject_reason"] == "amount_not_numeric"


def test_unparseable_date_is_rejected():
    clean, rejects = transform(frame(order_date=["2026-13-45"]), CUSTOMERS)
    assert len(clean) == 0
    assert rejects.iloc[0]["reject_reason"] == "date_not_parseable"


def test_unknown_customer_is_rejected():
    clean, rejects = transform(frame(cust_id=["C999"]), CUSTOMERS)
    assert len(clean) == 0
    assert rejects.iloc[0]["reject_reason"] == "unknown_customer"


def test_duplicate_keeps_last():
    clean, _ = transform(frame(order_id=["1", "1"], amount=["10.00", "12.00"]), CUSTOMERS)
    assert len(clean) == 1
    assert clean.iloc[0]["amount"] == 12.0


def test_load_verification_passes_when_counts_agree(tmp_path):
    db = tmp_path / "warehouse.db"

    assert load(loadable_rows(), db) == 2
    assert stored_ids(db) == {"1", "2"}

    # it is an upsert, not an insert: the same batch twice is still two rows
    assert load(loadable_rows(), db) == 2
    assert stored_ids(db) == {"1", "2"}


def test_load_verification_fails_when_rows_go_missing(tmp_path, monkeypatch):
    db = tmp_path / "warehouse.db"
    # pretend the warehouse kept only one of the two rows we sent
    monkeypatch.setattr("pipeline.count_stored", lambda conn, keys: len(keys) - 1)

    with pytest.raises(RuntimeError, match="load verification failed: sent 2 rows"):
        load(loadable_rows(), db)

    # the guard fires on a disagreeing count, not on a failed commit: both rows
    # really are in the table, which is exactly what a verified load promises
    assert stored_ids(db) == {"1", "2"}
```

```bash
python -m pytest -q
```

```text
.......                                                                   [100%]
7 passed in 0.43s
```

Why these seven tests and not fifty: five cover the rules that are easy to break when someone edits the cleaning code — a valid row survives unchanged, each reject rule fires, and deduplication keeps the last row. That is the whole contract of `transform`. The last two are the odd ones out: they touch the database, because the load guard in 5.3 can only run there. One proves the guard passes when the counts agree (and that re-running the same batch is still two rows, not four); the other fakes a missing row, asserts the guard raises, and then reads the table back to show both rows really landed — the guard is a lie detector, not a rollback.

A few pytest habits that pay off:

- Test the **pure** functions (transform, validation, parsing) first — they are cheapest and catch most edits. The exception worth making is a check only the database can produce: `test_load_verification_passes_when_counts_agree` and `test_load_verification_fails_when_rows_go_missing` pin down both sides of the load guard — and each one reads the table back with a plain `SELECT`, so the assertion is about the data, not about what `load()` says it did.
- One behaviour per test; the name should describe the behaviour, not the function.
- `pytest.raises(ValueError)` when the expected behaviour is to fail.
- When you fix a bug, write the test that would have caught it, first.

## 6.2 Linting and formatting

Stop arguing about style. `ruff` formats and lints in milliseconds, and it replaces a pile of older tools:

```bash
pip install ruff
ruff format .        # rewrite files in a consistent style
ruff check .         # report unused imports, undefined names, shadowed variables, common bugs
ruff check --fix .   # fix the safe ones automatically
```

The most valuable thing it catches is not style but **mistakes**: an unused variable, a name you meant to define, a comparison against `None` with `==`.

Type hints are optional and worth adding to function signatures you will keep:

```python
def transform(orders: pd.DataFrame, customers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    ...
```

`mypy` will check them. Start with hints on public functions only; do not let it become a project.

## 6.3 Version control, in six commands

```bash
git init
git status
git add .
git commit -m "Add orders pipeline"
git log --oneline
```

Before your first commit, create `.gitignore`:

```text
.venv/
__pycache__/
*.pyc
.env
data/
*.db
.ipynb_checkpoints/
```

Data and credentials do not belong in git. Code, config and schema do.

## 6.4 Orchestration: when cron stops being enough

| Tool | Use it when | Cost |
| --- | --- | --- |
| `cron` / Task Scheduler | one or two independent jobs, you are the only user | free, zero setup |
| **Airflow** | many jobs with dependencies, a team, existing infrastructure | the heavyweight standard; DAGs in Python |
| **Dagster** | you want assets, lineage and typed inputs, not just tasks | modern, opinionated, excellent local dev |
| **Prefect** | you want Python functions scheduled with almost no rewrite | lowest ceremony to start |
| Cloud scheduler (Cloud Scheduler, EventBridge, Azure Scheduler) | you are all-in on one cloud | pay per run, integrates with the rest |

The signal to move on from cron: you need "run B only if A succeeded", retries with backoff, backfills over a date range, or a UI that shows what ran and what failed.

The mental model they all share is a **DAG**: jobs with dependencies, run in order, with retries and logging on each step. Your `pipeline.py` becomes one task in it, unchanged.

## 6.5 dbt: when the transforms are all SQL

If your data is already in a warehouse and the transform is "join these tables and aggregate", writing Python is often the wrong tool. **dbt** lets you write each transform as a `SELECT` in a `.sql` file, and it handles dependency order, testing, documentation and incremental models.

```sql
-- models/revenue_by_month.sql
select
    date_trunc('month', order_date) as month,
    country,
    count(*)  as orders,
    sum(amount) as revenue
from {{ ref('stg_orders') }}
group by 1, 2
```

`{{ ref('stg_orders') }}` is a dependency: dbt builds the graph and runs things in the right order. Add `dbt test` for `not_null` and `unique` on keys, and you have the quality gates from Part 5, declaratively.

A very common modern split: **Python for extract and load** (APIs, files, messy sources), **dbt for transform inside the warehouse**. Learn pandas first regardless — you will still need it for the messy edges.

## 6.6 Docker: same environment everywhere

"Works on my laptop" dies here. A `Dockerfile` that pins Python and the dependencies:

```dockerfile
FROM python:3.14-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "pipeline.py"]
```

```bash
docker build -t orders-pipeline .
docker run --rm -v "$PWD/data:/app/data" orders-pipeline
```

This is the file to reach for when the pipeline must run somewhere that is not your machine. Keep `requirements.txt` (or a lockfile) accurate; that file *is* your environment.

## 6.7 Pulling from an API

The pattern is always the same three problems: pagination, rate limits, and partial failure.

```python
import time
import requests


def fetch_page(url, params, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            resp = requests.get(url, params=params, timeout=30)
            resp.raise_for_status()             # 4xx/5xx -> exception
            return resp.json()
        except requests.RequestException:
            if attempt == attempts:
                raise
            time.sleep(2 ** attempt)            # 2s, 4s, 8s - exponential backoff


rows, page = [], 1
while True:
    payload = fetch_page("https://api.example.com/orders", {"page": page, "per_page": 100})
    rows.extend(payload["data"])
    if not payload.get("next_page"):
        break
    page += 1
    time.sleep(0.5)                             # be a polite client
```

Things that will bite you: a `timeout` you forgot (the request hangs forever), a 429 you treated as a crash, a "successful" 200 that contains an error body, and a pagination cursor that repeats — so always keep a `seen` set of ids and stop if nothing new arrives.

Never commit the API key. `os.environ["API_TOKEN"]`, as in Part 2.

## 6.8 Files in the cloud

The same `pathlib` thinking, different scheme. With S3:

```python
import boto3

s3 = boto3.client("s3")
s3.download_file("my-bucket", "exports/orders.csv", "data/raw/orders.csv")
s3.upload_file("data/out/summary.csv", "my-bucket", "out/summary.csv")
```

`fsspec` (and `s3fs`) lets pandas read cloud paths directly: `pd.read_parquet("s3://bucket/path/")`. Either way, credentials come from the environment or an IAM role, never from code.

## 6.9 Scale: when pandas is not enough

| Data size | Tool | Why |
| --- | --- | --- |
| up to a few GB | pandas | the ecosystem, the docs, the familiarity |
| 1–100 GB, single machine | **Polars** | multi-core, lazy, streams larger than RAM |
| files on disk, SQL-shaped queries | **DuckDB** | query Parquet/CSV with SQL, no loading step |
| 100 GB+, cluster | **Spark** / warehouse | distributed, but a whole different operational world |

The honest advice: do not reach for Spark because a file is 2 GB. Try DuckDB or Polars first; they run on one machine and solve most of it.

```python
import duckdb

print(duckdb.sql("""
    SELECT country, round(SUM(amount), 2) AS revenue
    FROM 'data/out/orders_clean.parquet'
    GROUP BY country ORDER BY revenue DESC
"""))
```

## 6.10 What to learn next, in order

1. **SQL.** Depth here pays more than any Python library. Joins, `GROUP BY`, window functions (`ROW_NUMBER`, `LAG`), CTEs.
2. **Testing and git discipline.** The habits, not the tools.
3. **One orchestrator.** Pick Dagster or Prefect for a project; Airflow if your employer already runs it.
4. **dbt.** If your company has a warehouse, this is the job.
5. **Docker.** For reproducible runs.
6. **Cloud basics.** Object storage, IAM, one managed database or warehouse.
7. **Polars or DuckDB.** Whichever fits the work in front of you.
8. **Data modelling.** Star schemas, slowly changing dimensions, idempotent loads. This is what separates a data engineer from someone who writes scripts.

## 6.11 Resources worth your time

- [The Python Tutorial](https://docs.python.org/3/tutorial/) — the official one is genuinely good
- [pandas user guide](https://pandas.pydata.org/docs/user_guide/) — read the 10 Minutes to pandas page, then use it as a reference
- [SQLite documentation](https://sqlite.org/lang.html) — the SQL syntax reference is short and complete
- [dbt docs](https://docs.getdbt.com/) — start with the jaffle_shop tutorial
- [Dagster](https://dagster.io/) and [Prefect](https://www.prefect.io/) — both have excellent free local dev
- [DuckDB](https://duckdb.org/docs/) and [Polars](https://docs.pola.rs/) — read their "getting started" pages in one sitting
- *Fundamentals of Data Engineering* (Reis & Housley) — the map of the whole field
- Your own company's pipelines — read one end to end and ask the owner why each guard exists

## 6.12 A last piece of advice

Most of this job is not clever. It is asking "what happens if this runs twice?", "what if the file is empty?", "who finds out if this fails at 3am?", and then writing the five lines that answer it. You already have every tool you need for that. The rest is repetition.

Build the capstone on your own data next — a bank export, a fitness log, a folder of receipts. Same shape, your mess. That is when it clicks.
