# Part 5 · The capstone: a real, runnable pipeline

Everything so far, in one file. Save this as `pipeline.py` in your project root. It reads the two messy CSVs, cleans and validates them, joins the lookup, loads into SQLite with an upsert, writes a rejects file and a summary, logs everything, and exits with a meaningful status code.

Read it once top to bottom. Then we will take it apart.

Here is the same program as a map, so the code below has somewhere to land:

<figure class="fig">
<svg viewBox="0 0 420 532" role="img" aria-label="Pipeline map: raw CSVs are extracted, cleaned, validated, put through a quality gate, upserted into SQLite, and written out as parquet, summary and log.">
  <defs>
    <marker id="f3a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path class="arrowhead" d="M0 0 L10 5 L0 10 Z"/>
    </marker>
  </defs>
  <rect class="box" x="16" y="4" width="388" height="58" rx="10"/>
  <text class="mono" x="32" y="28">data/raw/</text>
  <text class="s" x="32" y="47">orders.csv and customers.csv, as exported</text>
  <path class="arrow" d="M210 62 V78" marker-end="url(#f3a)"/>
  <rect class="step" x="16" y="80" width="388" height="58" rx="10"/>
  <text class="t" x="32" y="104">1 · Extract</text>
  <text class="s" x="32" y="123">two read_csv calls; everything arrives as text</text>
  <path class="arrow" d="M210 138 V154" marker-end="url(#f3a)"/>
  <rect class="step" x="16" y="156" width="388" height="58" rx="10"/>
  <text class="t" x="32" y="180">2 · Clean</text>
  <text class="s" x="32" y="199">strip, upper, to_numeric, to_datetime</text>
  <path class="arrow" d="M210 214 V230" marker-end="url(#f3a)"/>
  <rect class="step" x="16" y="232" width="388" height="58" rx="10"/>
  <text class="t" x="32" y="256">3 · Validate</text>
  <text class="s" x="32" y="275">four reject rules; failures go to rejects_&lt;date&gt;.csv</text>
  <path class="arrow" d="M210 290 V306" marker-end="url(#f3a)"/>
  <rect class="step" x="16" y="308" width="388" height="58" rx="10"/>
  <text class="t" x="32" y="332">4 · Quality gate</text>
  <text class="s" x="32" y="351">too many rejects → log it, exit 1, nothing loaded</text>
  <path class="arrow" d="M210 366 V382" marker-end="url(#f3a)"/>
  <rect class="step" x="16" y="384" width="388" height="58" rx="10"/>
  <text class="t" x="32" y="408">5 · Load</text>
  <text class="s" x="32" y="427">upsert on order_id, so a re-run changes nothing</text>
  <path class="arrow" d="M210 442 V458" marker-end="url(#f3a)"/>
  <rect class="box" x="16" y="460" width="388" height="58" rx="10"/>
  <text class="t" x="32" y="484">6 · Outputs</text>
  <text class="s" x="32" y="503">warehouse.db · parquet · summary csv · one log line</text>
</svg>
<figcaption>The input at the top, then six stages, all in one file. Step 4 is the one people forget: a pipeline that cannot stop is worse than one that crashes.</figcaption>
</figure>

## 5.1 The code

```python
"""pipeline.py - a tiny end-to-end ETL job.

extract   : data/raw/orders.csv + data/raw/customers.csv
transform : clean, validate, enrich
load      : SQLite warehouse (upsert, so it is safe to re-run)

Run it:
    python pipeline.py --run-date 2026-01-06
"""
import argparse
import logging
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("pipeline")

DDL = """
CREATE TABLE IF NOT EXISTS fact_orders (
    order_id    TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    country     TEXT,
    order_date  TEXT NOT NULL,
    amount      REAL NOT NULL,
    loaded_at   TEXT NOT NULL
);
"""

UPSERT = """
INSERT INTO fact_orders (order_id, customer_id, country, order_date, amount, loaded_at)
VALUES (?, ?, ?, ?, ?, ?)
ON CONFLICT(order_id) DO UPDATE SET
    customer_id = excluded.customer_id,
    country     = excluded.country,
    order_date  = excluded.order_date,
    amount      = excluded.amount,
    loaded_at   = excluded.loaded_at;
"""

REJECT_RULES = [
    ("missing_order_id", lambda df: df["order_id"].isna()),
    ("missing_customer_id", lambda df: df["customer_id"].isna()),
    ("amount_not_numeric", lambda df: df["amount"].isna()),
    ("date_not_parseable", lambda df: df["order_date"].isna()),
]


def extract(raw_dir):
    """Read the source files. Everything arrives as text; cast later."""
    orders = pd.read_csv(raw_dir / "orders.csv", dtype="string")
    customers = pd.read_csv(raw_dir / "customers.csv", dtype="string")
    return orders, customers


def transform(orders, customers):
    """Clean and validate. Returns (clean_rows, rejected_rows)."""
    df = orders.rename(columns={"cust_id": "customer_id"})

    for col in ["order_id", "customer_id", "currency"]:
        df[col] = df[col].str.strip()
    df["currency"] = df["currency"].str.upper()

    df["amount"] = pd.to_numeric(
        df["amount"].str.replace(",", "", regex=False).str.strip(),
        errors="coerce",
    )
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    # the same order_id may arrive twice; the last version is the correction
    df = df.drop_duplicates(subset=["order_id"], keep="last")

    masks = [rule(df) for _, rule in REJECT_RULES]
    df["reject_reason"] = np.select(masks, [name for name, _ in REJECT_RULES], default="")
    rejects = df[df["reject_reason"] != ""].copy()
    clean = df[df["reject_reason"] == ""].drop(columns="reject_reason")

    clean = clean.merge(
        customers[["customer_id", "country"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )

    # an order we cannot attribute to a known customer is not loadable
    unknown = clean["country"].isna()
    rejects = pd.concat(
        [rejects, clean[unknown].assign(reject_reason="unknown_customer")],
        ignore_index=True,
    )
    clean = clean[~unknown].copy()

    return clean, rejects


def count_stored(conn, keys):
    """How many of these order_ids are actually in the table right now?"""
    conn.execute(
        "CREATE TEMP TABLE IF NOT EXISTS batch_ids (order_id TEXT PRIMARY KEY)"
    )
    conn.execute("DELETE FROM batch_ids")
    conn.executemany("INSERT INTO batch_ids (order_id) VALUES (?)", keys)
    return conn.execute(
        """
        SELECT COUNT(*)
        FROM fact_orders f
        JOIN batch_ids b ON b.order_id = f.order_id
        """
    ).fetchone()[0]


def load(clean, db_path):
    """Upsert into SQLite, then prove the warehouse holds every row we sent."""
    loaded_at = datetime.now(UTC).isoformat(timespec="seconds")
    rows = [
        (
            r.order_id,
            r.customer_id,
            r.country,
            r.order_date.date().isoformat(),
            float(r.amount),
            loaded_at,
        )
        for r in clean.itertuples(index=False)
    ]
    keys = [(row[0],) for row in rows]

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(DDL)
        conn.executemany(UPSERT, rows)
        conn.commit()

        # the log line is a claim; this count is the proof
        stored = count_stored(conn, keys)
        if stored != len(rows):
            raise RuntimeError(
                f"load verification failed: sent {len(rows)} rows, "
                f"found {stored} of them in {Path(db_path).as_posix()}"
            )
        return len(rows)
    finally:
        conn.close()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Load daily orders into the warehouse.")
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("data/out"))
    parser.add_argument("--db", type=Path, default=Path("data/warehouse.db"))
    parser.add_argument("--run-date", default=datetime.now(UTC).date().isoformat())
    parser.add_argument("--since", default=None, help="only rows on/after this date (YYYY-MM-DD)")
    parser.add_argument("--max-reject-rate", type=float, default=0.25)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s"
    )
    log.info("run_date=%s input=%s", args.run_date, args.input.as_posix())

    orders, customers = extract(args.input)
    log.info("extracted: %d order rows, %d customers", len(orders), len(customers))

    clean, rejects = transform(orders, customers)
    total = len(clean) + len(rejects)
    reject_rate = len(rejects) / total if total else 0.0
    log.info(
        "transformed: %d clean, %d rejected (%.0f%% rejected)",
        len(clean), len(rejects), reject_rate * 100,
    )

    if total == 0:
        log.error("no input rows at all - is the export broken?")
        return 1
    if reject_rate > args.max_reject_rate:
        log.error(
            "reject rate %.0f%% exceeds the %.0f%% limit - stopping",
            reject_rate * 100, args.max_reject_rate * 100,
        )
        return 1

    if args.since:
        clean = clean[clean["order_date"] >= pd.Timestamp(args.since)]
        log.info("incremental: %d rows on/after %s", len(clean), args.since)

    args.out.mkdir(parents=True, exist_ok=True)
    try:
        loaded = load(clean, args.db)
    except RuntimeError as exc:
        log.error("%s", exc)
        return 1
    clean.to_parquet(args.out / "orders_clean.parquet", index=False)
    rejects.to_csv(args.out / f"rejects_{args.run_date}.csv", index=False)

    summary = (
        clean.groupby("country", as_index=False)
        .agg(orders=("order_id", "count"), revenue=("amount", "sum"))
        .round(2)
    )
    summary.to_csv(args.out / f"summary_{args.run_date}.csv", index=False)

    log.info("loaded %d rows; summary:\n%s", loaded, summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## 5.2 Running it

```bash
python pipeline.py --run-date 2026-01-06
```

```text
2026-11-29 19:05:03,069 INFO    run_date=2026-01-06 input=data/raw
2026-11-29 19:05:03,073 INFO    extracted: 20 order rows, 4 customers
2026-11-29 19:05:03,087 INFO    transformed: 15 clean, 4 rejected (21% rejected)
2026-11-29 19:05:03,136 INFO    loaded 15 rows; summary:
country  orders  revenue
     UK       7   332.45
     US       8  1717.94
```

Run it a second time, unchanged, and check the warehouse:

```bash
python pipeline.py --run-date 2026-01-06
python -c "import sqlite3; print(sqlite3.connect('data/warehouse.db').execute('select count(*) from fact_orders').fetchone()[0])"
```

```text
15
```

Fifteen, not thirty. That is idempotency, and it is the difference between a script and a pipeline.

`load()` also checks itself now. After the upsert it puts this batch's `order_id`s into a temporary table, joins them back to `fact_orders`, and refuses to report success if any of them is missing. When I forced one row to be dropped, the run failed like this instead of printing `loaded 15 rows`:

```text
load verification failed: sent 15 rows, found 14 of them in data/guardtest.db
```

The count is of **the rows this run wrote**, not the whole table — which is why `--since 2026-02-01` can load one row into a fifteen-row table and still pass. Compare the batch against the table by key; never assume `COUNT(*) == len(rows)`.

Break it on purpose — tighten the quality gate:

```bash
python pipeline.py --run-date 2026-01-06 --max-reject-rate 0.05
echo $?     # 1  <- non-zero, so the scheduler knows it failed
```

```text
2026-11-29 19:05:04,748 ERROR   reject rate 21% exceeds the 5% limit - stopping
```

It stopped *before* loading anything. No partial data, no silent corruption, just an error a human can act on. That message is what you want at 3am.

The files it leaves behind:

```text
data/out/orders_clean.parquet
data/out/rejects_2026-01-06.csv
data/out/summary_2026-01-06.csv
```

The rejects file is the useful one:

```text
order_id,customer_id,order_date,amount,currency,reject_reason,country
1004,C004,2026-01-03,,GBP,amount_not_numeric,
1006,,2026-01-04,10.0,GBP,missing_customer_id,
1008,C001,,15.0,GBP,date_not_parseable,
1007,C999,2026-01-04,77.1,GBP,unknown_customer,
```

Someone can now fix the source system, instead of asking you why revenue is short.

## 5.3 Check the load with SQL, not with hope

That self-check runs inside the same process, through the same connection, using the same code path that did the insert. It catches a silently dropped row, but it is still the pipeline grading its own homework. The check that counts asks the warehouse, in SQL, from a separate program:

```bash
python query.py
```

```text
data/warehouse.db: 15 rows, last loaded 2026-11-29T20:59:36+00:00
country  orders  revenue
     US       8  1717.94
     UK       7   332.45

  month  orders  revenue
2026-01      14  1962.90
2026-02       1    87.49
```

`query.py` is a third script in your folder, and it only ever reads:

```python
"""query.py - read the warehouse back with SQL.

Run it after pipeline.py:
    python query.py
    python query.py --country UK
"""
import argparse
import sqlite3
from pathlib import Path

import pandas as pd

BY_COUNTRY = """
    SELECT country,
           COUNT(*)              AS orders,
           ROUND(SUM(amount), 2) AS revenue
    FROM fact_orders
    {where}
    GROUP BY country
    ORDER BY revenue DESC
"""

BY_MONTH = """
    SELECT substr(order_date, 1, 7) AS month,
           COUNT(*)                 AS orders,
           ROUND(SUM(amount), 2)    AS revenue
    FROM fact_orders
    GROUP BY month
    ORDER BY month
"""


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Query the orders warehouse.")
    parser.add_argument("--db", type=Path, default=Path("data/warehouse.db"))
    parser.add_argument("--country", default=None, help="only this country, e.g. UK")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if not args.db.exists():
        print(f"no database at {args.db.as_posix()}")
        print("run the load first: python pipeline.py --run-date 2026-01-06")
        return 1

    conn = sqlite3.connect(args.db)
    try:
        total, last_load = conn.execute(
            "SELECT COUNT(*), MAX(loaded_at) FROM fact_orders"
        ).fetchone()
        print(f"{args.db.as_posix()}: {total} rows, last loaded {last_load}")

        if args.country:
            frame = pd.read_sql_query(
                BY_COUNTRY.format(where="WHERE country = ?"),
                conn,
                params=(args.country,),
            )
        else:
            frame = pd.read_sql_query(BY_COUNTRY.format(where=""), conn)
        print(frame.to_string(index=False))

        print()
        print(pd.read_sql_query(BY_MONTH, conn).to_string(index=False))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Four things are worth taking from it:

- **The totals agree with the pandas summary** the pipeline printed (`US 8 1717.94`, `UK 7 332.45`). Two programs, two code paths, one number. That is what "verified" means — and if they ever disagree, one layer is lying and you want to find out before somebody builds a dashboard on it.
- **`--country UK` goes through a `?` placeholder**, not an f-string (4.7), so `O'Brien` and `'; DROP TABLE` are treated as data.
- **It never writes.** No `INSERT`, no `commit`. A read-only tool is safe to hand to an analyst.
- **The two reports group differently** — by country, and by month — which is why 14 orders appear in January and 1 in February. When two dashboards disagree, check what they group by first.

It filters, too — and the filter is a parameter, not string concatenation:

```bash
python query.py --country UK
```

```text
data/warehouse.db: 15 rows, last loaded 2026-11-29T20:59:36+00:00
country  orders  revenue
     UK       7   332.45

  month  orders  revenue
2026-01      14  1962.90
2026-02       1    87.49
```

And when the database is missing, it says so and exits 1 instead of pretending:

```bash
python query.py --db data/nope.db
```

```text
no database at data/nope.db
run the load first: python pipeline.py --run-date 2026-01-06
```

You can also look at the file with your eyes: **DB Browser for SQLite** (free) opens `data/warehouse.db` as tables you can filter by clicking. It is a normal file, and a whole database.

## 5.4 Why it is built this way

| Piece | The reason |
| --- | --- |
| `extract` / `transform` / `load` as separate functions | Each can be tested and run on its own; the seams are where bugs live |
| `transform` takes frames and returns frames | No file paths, no database, no clock inside it — so it is testable (Part 6) |
| `argparse` | The scheduler passes dates and paths; no editing code to change a run |
| `logging` with timestamps | The log is your only witness when nobody watched the run |
| Reject reasons, not silent dropping | Data quality problems get fixed at the source |
| Quality gate + non-zero exit | A pipeline that cannot fail cannot be trusted |
| Upsert on a primary key | Safe to re-run after a crash, safe to backfill |
| `finally: conn.close()` | Does not leak connections or leave transactions open |
| Load verification after the upsert | A log line is a claim; counting the keys back out of the database turns it into evidence |
| `main(argv=None)` returning an int | Callable from tests and from the command line |
| `if __name__ == "__main__"` | Importing the module (e.g. from a test) does not run the job |

## 5.5 Scheduling it

On Linux or macOS, `cron` is enough:

```bash
# every day at 06:00
0 6 * * * cd /srv/etl && /srv/etl/.venv/bin/python pipeline.py --run-date $(date +\%F) >> /var/log/etl.log 2>&1
```

Note the full path to the venv's `python` — cron does not know about your activated shell, your PATH, or your aliases. That single fact causes a large share of "but it works on my laptop".

On Windows, Task Scheduler with the action "Start a program": `C:\etl\.venv\Scripts\python.exe` and arguments `pipeline.py --run-date 2026-01-06`, with "Start in" set to `C:\etl`.

Once you have more than a handful of jobs, or jobs that depend on each other, move to a real orchestrator (Part 6).

## 5.6 The checklist before you call it done

- [ ] Re-running produces the same result (idempotent load, upsert on a key)
- [ ] Missing input fails loudly with a clear message
- [ ] Row counts are logged in and out
- [ ] Rejected rows are written somewhere with a reason
- [ ] A quality gate stops the run on bad data, and exits non-zero
- [ ] It logs to a file or stderr with timestamps, not `print`
- [ ] The load is verified against the database by key, not by trusting the count in the log
- [ ] Secrets come from the environment, not the source
- [ ] Times and dates are timezone-aware or explicitly UTC
- [ ] `transform` is covered by at least one test
- [ ] Someone other than you knows it exists and where the log is

Get all eleven and you are ahead of a surprising amount of the industry.

## 5.7 Ways to extend it

1. **Multiple input files.** Replace `read_csv` with a loop over `raw_dir.glob("orders_*.csv")` and `pd.concat`.
2. **A config file.** Move paths, thresholds and column maps into `config.toml` or `config.yaml`, loaded once.
3. **A control table.** Store `job_name, last_success_at` in SQLite instead of computing a watermark.
4. **Retries.** Wrap `extract` in a retry with backoff for network sources.
5. **Alerting.** On a non-zero exit, send a Slack message or an email with the last 20 log lines.
6. **More sources.** Add a Postgres extract with `psycopg` and a JSON API extract with `requests`, keeping the same transform.
7. **Tests.** Part 6 gives you the first one.
