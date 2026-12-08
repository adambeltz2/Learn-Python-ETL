# Reference

Bookmark this. It is the stuff you will look up rather than remember.

## Libraries and imports

The four shapes of `import`, in one place. Why any of this works: Part 1, section 1.15.

| Import line | You then type |
| --- | --- |
| `import csv` | `csv.DictReader` |
| `import json` | `json.loads(...)` |
| `import sqlite3` | `sqlite3.connect(path)` |
| `from pathlib import Path` | `Path("data/raw")` |
| `from datetime import UTC, datetime` | `datetime.now(UTC)` |
| `import logging` | `logging.getLogger(__name__)` |
| `import argparse` | `argparse.ArgumentParser()` |
| `import pandas as pd` | `pd.read_csv(...)` |
| `import numpy as np` | `np.where(...)` |
| `import pytest` | `pytest.raises(...)` |
| `from pipeline import load` | `load(...)` |

Everything above ships with Python except `pandas`, `numpy` and `pytest`: those need `pip install pandas pyarrow pytest` (numpy arrives with pandas). `as` is only a nickname. And `ModuleNotFoundError` means the venv is off — the prompt must start with `(.venv)` — or the library was never installed in this environment.

## Python essentials

| Task | Code |
| --- | --- |
| Format a value | `f"{amount:,.2f}"` |
| Convert text to number | `float("1,200.5".replace(",", ""))` |
| Convert to text | `str(1001)` |
| Round | `round(2.567, 2)` |
| Check for missing | `if value is None:` |
| Safe dict lookup | `row.get("country", "UNKNOWN")` |
| Loop with index | `for i, row in enumerate(rows, start=1):` |
| Filter a list | `[r for r in rows if r["amount"] > 100]` |
| Transform a list | `[r["amount"] * 100 for r in rows]` |
| Dict from list | `{r["id"]: r for r in rows}` |
| Unique values, order kept | `list(dict.fromkeys(values))` |
| Sort by a field | `sorted(rows, key=lambda r: r["amount"], reverse=True)` |
| Sum with a condition | `sum(1 for r in rows if r["ok"])` |
| Tally by key | `totals[k] = totals.get(k, 0) + v` |

## Files and paths

| Task | Code |
| --- | --- |
| Path object | `p = Path("data/raw/orders.csv")` |
| Join paths | `folder / "orders.csv"` |
| Parts | `p.name`, `p.stem`, `p.suffix`, `p.parent` |
| Exists | `p.exists()` |
| Make folders | `folder.mkdir(parents=True, exist_ok=True)` |
| List files | `sorted(folder.glob("*.csv"))` |
| Read text | `p.read_text(encoding="utf-8")` |
| Write text | `p.write_text(text, encoding="utf-8")` |
| Read CSV | `with open(p, newline="", encoding="utf-8") as f:` |
| Dict rows | `csv.DictReader(f)` |
| Write CSV | `csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")` |
| JSON | `json.loads(...)` / `json.dumps(obj, indent=2)` |

## pandas

| Task | Code |
| --- | --- |
| Read CSV | `pd.read_csv(path, dtype="string")` |
| Read Parquet | `pd.read_parquet(path)` |
| Read SQL | `pd.read_sql_query(sql, conn)` |
| First look | `df.head()`, `df.shape`, `df.dtypes`, `df.info()` |
| One column | `df["amount"]` |
| Several columns | `df[["order_id", "amount"]]` |
| Rows and columns | `df.loc[mask, ["a", "b"]]` |
| Filter | `df[df["amount"] > 100]` |
| Two conditions | `df[(df["a"] > 1) & (df["b"] == "x")]` |
| Query string | `df.query("amount > 100 and country == 'UK'")` |
| New column | `df["pence"] = (df["amount"] * 100).round()` |
| Conditional column | `np.where(df["a"] > 1000, "gold", "standard")` |
| To number | `pd.to_numeric(s, errors="coerce")` |
| To date | `pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")` |
| Text ops | `df["c"].str.strip().str.upper()` |
| Contains | `df["c"].str.contains("UK")` |
| In a list | `df["c"].isin(["UK", "US"])` |
| Missing | `df["c"].isna()`, `.notna()`, `.fillna(0)`, `.dropna(subset=[...])` |
| Duplicates | `df.drop_duplicates(subset=["id"], keep="last")` |
| Rename | `df.rename(columns={"cust_id": "customer_id"})` |
| Join | `df.merge(other, on="id", how="left", validate="many_to_one")` |
| Group | `df.groupby(["a"], as_index=False).agg(n=("id", "count"))` |
| Sort | `df.sort_values(["a", "b"], ascending=[True, False])` |
| Top n | `df.nlargest(5, "amount")` |
| Date parts | `df["d"].dt.year`, `.dt.to_period("M")`, `.dt.date` |
| Pivot | `df.pivot_table(index="country", values="amount", aggfunc="sum")` |
| Write CSV | `df.to_csv(path, index=False)` |
| Write Parquet | `df.to_parquet(path, index=False)` |
| Row to tuple for SQL | `for r in df.itertuples(index=False):` |

## SQL and sqlite3

| Task | Code |
| --- | --- |
| Connect | `conn = sqlite3.connect("data/warehouse.db")` |
| Create table | `conn.execute(DDL)` |
| Insert one | `conn.execute(sql, (v1, v2))` |
| Insert many | `conn.executemany(sql, list_of_tuples)` |
| Save | `conn.commit()` |
| Read rows | `conn.execute(sql).fetchone()` / `.fetchall()` |
| Read as DataFrame | `pd.read_sql_query(sql, conn)` |
| Close | `conn.close()` in a `finally` |
| Upsert | `ON CONFLICT(key) DO UPDATE SET col = excluded.col` |
| Index | `CREATE INDEX IF NOT EXISTS idx ON t (col)` |
| Watermark | `SELECT MAX(order_date) FROM t` |

## Glossary

| Term | Meaning |
| --- | --- |
| **Idempotent** | Running it twice has the same effect as running it once |
| **Upsert** | Insert, or update if the row already exists |
| **Primary key** | The column(s) that uniquely identify a row; the database enforces uniqueness |
| **Watermark** | How far a load has got, used to fetch only newer data |
| **Idempotent full reload** | Truncate-and-reload; simple, but needs a window and loses history |
| **Staging table** | A scratch table you validate in, then swap or merge into the real one |
| **Dimension / fact** | Lookup table (customers) / event table (orders). A star schema in two words |
| **SCD** | Slowly changing dimension: how you keep history when a customer's address changes |
| **DAG** | Directed acyclic graph: jobs with dependencies, no loops |
| **Orchestrator** | The thing that runs your jobs in order, retries them, and shows you the log |
| **Schema drift** | The source's columns changed and your code did not |
| **Reject rate** | Share of rows that failed validation; your main data quality number |
| **Backfill** | Re-running history for past dates |
| **Lineage** | Which upstream data produced this table |

## Error decoder

| You see | It usually means | Do this |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'pandas'` | wrong environment | activate `.venv`, or `pip install pandas` |
| `FileNotFoundError` | relative path, or the run started in the wrong folder | print `Path.cwd()`, build paths from `__file__` |
| `PermissionError` | file open in Excel, or no write access | close Excel; check the folder |
| `KeyError: 'amount'` | column name mismatch, often after a rename | print `list(df.columns)` |
| `TypeError: unsupported operand` | text where a number was expected | `pd.to_numeric` / `float()` first |
| `ValueError: could not convert string to float` | `"1,200.50"` or `"N/A"` | strip separators, use `errors="coerce"` |
| `The truth value of a Series is ambiguous` | `and`/`or` on a mask | use `&` / `~` with brackets |
| `UNIQUE constraint failed` | duplicate primary key | use an upsert |
| `database is locked` | concurrent SQLite writers | one writer, or move to Postgres |
| `table X has no column named Y` | schema drift | recreate or `ALTER TABLE` (4.10) |
| `IndentationError` | mixed tabs and spaces | 4 spaces per level, everywhere |
| Exit code 1 with no traceback | your own `return 1` / `sys.exit(1)` | read the log line just above |

## Answer sketches

A sketch for every exercise, in the order you meet them, so no exercise is a puzzle
with no way to check it. They are sketches, not the only right answer: if yours
prints the same thing, yours is right.

### Exercise 1.1 · Filter {: #answer-1-1 }

Print the ids of orders over 100:

```python
for o in orders:
    if o["amount"] > 100:
        print(o["order_id"])
```

### Exercise 1.2 · Format {: #answer-1-2 }

```python
for o in orders:
    print(f"{o['order_id']} | {o['customer']} | £{o['amount']:.2f}")
```

`1001 | Ada | £25.00`. The `:.2f` is the part that makes `25.0` print as `25.00`.

### Exercise 1.3 · Tally {: #answer-1-3 }

Count per customer:

```python
counts = {}
for o in orders:
    counts[o["customer"]] = counts.get(o["customer"], 0) + 1
```

### Exercise 1.4 · Pence to pounds {: #answer-1-4 }

```python
def pence_to_pounds(pence):
    return round(pence / 100, 2)
```

### Exercise 1.5 · Comprehension {: #answer-1-5 }

```python
labels = ["LARGE" if o["amount"] > 100 else "small" for o in orders]
# ['small', 'LARGE', 'LARGE']
```

The `if`/`else` before the `for` chooses the value; an `if` after the `for` would
filter. Same keyword, two different jobs.

### Exercise 1.6 · Dedupe and sort {: #answer-1-6 }

```python
sorted(set(["b", "a", "b", "c"]))                  # ['a', 'b', 'c']
sorted(dict.fromkeys(["b", "a", "b", "c"]))         # same, order-stable
```

### Exercise 1.7 · Dict comprehension {: #answer-1-7 }

```python
counts = {
    name: sum(1 for o in orders if o["customer"] == name)
    for name in {o["customer"] for o in orders}
}
# {'Ada': 2, 'Grace': 1}
```

The inner `{o["customer"] for o in orders}` is itself a set comprehension: it
gives the names once each, which is what the outer loop needs.

The Part 2 exercises run on the script from 2.11, so `rows`, `clean`, `rejects`,
`RAW` and `OUT` already exist.

### Exercise 2.1 · Count rows {: #answer-2-1 }

```python
with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
    row_count = sum(1 for _ in csv.DictReader(f))
```

### Exercise 2.2 · Total {: #answer-2-2 }

Total, ignoring unparseable values:

```python
with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

total = sum(
    v for v in (parse_amount(r["amount"]) for r in rows) if v is not None
)
print(f"{total:.2f}")
```

### Exercise 2.3 · Filter and write {: #answer-2-3 }

```python
uk = [
    r for r in clean
    if r["currency"].strip().upper() == "GBP"
    and r["cust_id"].strip().startswith("C00")
]
with open(OUT / "uk_orders.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(uk[0].keys()))
    writer.writeheader()
    writer.writerows(uk)
print(len(uk))
```

That is 17 of the 19 clean rows: 1006 has no customer id at all, and `""` does not
start with `C00`; 1007 belongs to `C999`. Reading the fieldnames off the first row
keeps the source's column order in the header.

### Exercise 2.4 · Manifest {: #answer-2-4 }

```python
import json
from datetime import date

manifest = {
    "run_date": date.today().isoformat(),
    "input": "data/raw/orders.csv",
    "rows": len(rows),
    "clean": len(clean),
    "rejected": len(rejects),
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
```

`indent=2` because a human will read this file. The run date, not the run time: a
manifest a scheduler can diff by day is a manifest it can compare with yesterday.

### Exercise 2.5 · Checks {: #answer-2-5 }

Guard on row count:

```python
if len(rows) < 10:
    raise ValueError(f"orders.csv has only {len(rows)} rows - expected at least 10")
```

Raise it before the loop, not after: a truncated export should cost one line of
output, not a half-written output file you then have to undo.

### Exercise 2.6 · Bad path {: #answer-2-6 }

```python
BASE = Path(__file__).parent      # the folder this script lives in
RAW = BASE / "data" / "raw"
```

`Path("data/raw")` is resolved against the folder you *ran from*;
`Path(__file__).parent` is resolved against the folder the *script* is in. Run
`python ../etl-course/job.py` from your home folder and the first version raises
`FileNotFoundError` while the second does not. Cron and Windows shortcuts both
start a script somewhere else, which is why this is the version that survives.

### Exercise 2.7 · Stretch, JSON {: #answer-2-7 }

```python
import json

records = json.loads((RAW / "orders.json").read_text(encoding="utf-8"))
clean = [
    {**r, "amount": parse_amount(r["amount"])}
    for r in records
    if parse_amount(r["amount"]) is not None
]
rejects = [r for r in records if parse_amount(r["amount"]) is None]
```

Only the read changes: `json.loads` hands back the same list of dicts that
`csv.DictReader` did, so the loop after it is untouched. If the export can repeat
an id, dedupe first with `{r["order_id"]: r for r in records}`.

The Part 3 exercises use what `clean_orders.py` leaves behind in 3.14: `orders`,
`clean`, `rejects` and `customers`.

### Exercise 3.1 · Profile {: #answer-3-1 }

```python
print(clean.shape)                        # (15, 8): 15 rows, 8 columns
print(clean["customer_id"].nunique())     # 4
print(clean["order_date"].min())          # 2026-01-02 00:00:00
print(clean["order_date"].max())          # 2026-02-02 00:00:00
```

`nunique()` counts distinct values, so four customers bought something.
`shape` is rows and columns in that order, which is worth knowing before you
quote either number to anybody.

### Exercise 3.2 · Currency {: #answer-3-2 }

```python
clean["currency"].value_counts()
```

After the `.str.upper()` in the cleaning script this is one value: `GBP`, 15 rows.
Two currencies would mean the amounts are not comparable — adding pounds to
dollars produces a number, and the number is wrong. Convert to one currency
before you sum, or keep them apart.

### Exercise 3.3 · Revenue per customer {: #answer-3-3 }

```python
(
    clean.groupby(["customer_id", "name"], as_index=False)
    .agg(orders=("order_id", "count"), revenue=("amount", "sum"))
    .sort_values("revenue", ascending=False)
)
```

### Exercise 3.4 · Big spenders {: #answer-3-4 }

```python
revenue = (
    clean.groupby(["customer_id", "name"], as_index=False)
    .agg(revenue=("amount", "sum"))
)
revenue[revenue["revenue"] > 500]      # Katherine Johnson, 1349.98
```

The filter goes after the groupby, because you are filtering totals, not rows.

### Exercise 3.5 · Monthly {: #answer-3-5 }

```python
(
    clean.assign(month=clean["order_date"].dt.to_period("M").astype("string"))
    .groupby("month", as_index=False)
    .agg(orders=("order_id", "count"), revenue=("amount", "sum"))
    .round(2)
)
```

2026-01 is 14 orders and 1962.90; 2026-02 is 1 order and 87.49. `to_period("M")`
is the calendar month; `.dt.month` would quietly merge January 2026 with January
2027.

### Exercise 3.6 · Rejects {: #answer-3-6 }

Rejects by reason:

```python
rejects.groupby("reject_reason").size().reset_index(name="rows")
```

### Exercise 3.7 · Quality gate {: #answer-3-7 }

```python
rate = len(rejects) / (len(clean) + len(rejects))
if rate > 0.10:
    raise ValueError(f"reject rate {rate:.0%} exceeds 10%")
```

### Exercise 3.8 · Stretch, days since signup {: #answer-3-8 }

```python
customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")
joined = clean.merge(
    customers[["customer_id", "signup_date"]], on="customer_id", how="left"
)
joined["days_since_signup"] = (joined["order_date"] - joined["signup_date"]).dt.days
joined[["order_id", "days_since_signup"]].head(3)
# 1001 -> 718, 1002 -> 792, 1003 -> 290
```

Both columns have to be datetimes before you subtract, or pandas is subtracting
text. `.dt.days` turns the difference into a whole number you can bucket.

The Part 4 exercises use `data/warehouse.db`. Exercise 4.1 builds `fact_orders`
from the Parquet file Part 3 wrote; the rest assume it is there.

### Exercise 4.1 · Create and load {: #answer-4-1 }

```python
import sqlite3

import pandas as pd

clean = pd.read_parquet("data/out/orders_clean.parquet")
conn = sqlite3.connect("data/warehouse.db")
conn.execute(
    """
    CREATE TABLE IF NOT EXISTS fact_orders (
        order_id    TEXT PRIMARY KEY,
        customer_id TEXT NOT NULL,
        order_date  TEXT NOT NULL,
        amount      REAL NOT NULL
    )
    """
)
conn.executemany(
    "INSERT INTO fact_orders VALUES (?, ?, ?, ?)",
    [
        (r.order_id, r.customer_id, r.order_date.date().isoformat(), float(r.amount))
        for r in clean.itertuples(index=False)
    ],
)
conn.commit()
print(conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0])   # 15
conn.close()
```

`itertuples(index=False)` gives one plain tuple per row, which is exactly what
`executemany` wants. `float(...)` and `.date().isoformat()` are there because
SQLite has no pandas types: it takes text, numbers and nulls.

### Exercise 4.2 · Idempotency {: #answer-4-2 }

```bash
python pipeline.py --run-date 2026-01-06
python pipeline.py --run-date 2026-01-06
python -c "import sqlite3; print(sqlite3.connect('data/warehouse.db').execute('select count(*) from fact_orders').fetchone()[0])"
```

`15` both times. A plain `INSERT` would fail on the second run with `UNIQUE
constraint failed`, because `order_id` is the primary key;
`ON CONFLICT(order_id) DO UPDATE` is what turns that failure into an update, and
that is what makes the rerun safe.

### Exercise 4.3 · Correction {: #answer-4-3 }

Change 1003's amount to `999.00` in `data/raw/orders.csv`, run
`python pipeline.py --run-date 2026-01-06` again, then ask the warehouse:

```python
import sqlite3

conn = sqlite3.connect("data/warehouse.db")
print(
    conn.execute(
        "SELECT COUNT(*), MAX(amount) FROM fact_orders WHERE order_id = '1003'"
    ).fetchone()
)
# (1, 999.0): one row, holding the corrected amount
```

One row, not two. The upsert updated the row it already had.

### Exercise 4.4 · Dimension table {: #answer-4-4 }

```python
import sqlite3

import pandas as pd

customers = pd.read_csv("data/raw/customers.csv", dtype="string")
conn = sqlite3.connect("data/warehouse.db")
conn.execute(
    """
    CREATE TABLE IF NOT EXISTS dim_customers (
        customer_id TEXT PRIMARY KEY,
        name        TEXT,
        country     TEXT,
        signup_date TEXT
    )
    """
)
conn.executemany(
    "INSERT INTO dim_customers VALUES (?, ?, ?, ?) "
    "ON CONFLICT(customer_id) DO UPDATE SET "
    "name = excluded.name, country = excluded.country, signup_date = excluded.signup_date",
    list(customers.itertuples(index=False, name=None)),
)
conn.commit()
print(conn.execute("SELECT * FROM dim_customers").fetchall())
# ('C001', 'Ada Lovelace', 'UK', '2024-01-15'), ...
```

A dimension is a lookup table, and a lookup table that changes needs the same
upsert as a fact table — otherwise the second load fails on the primary key.

### Exercise 4.5 · Integrity check {: #answer-4-5 }

```sql
SELECT o.order_id
FROM fact_orders o
LEFT JOIN dim_customers c ON c.customer_id = o.customer_id
WHERE c.customer_id IS NULL;
```

### Exercise 4.6 · Watermark {: #answer-4-6 }

```bash
python pipeline.py --run-date 2026-01-06 --since 2026-02-01   # loads 1 row
python pipeline.py --run-date 2026-01-06 --since 2026-02-03   # loads 0 rows
```

```python
last = conn.execute("SELECT MAX(order_date) FROM fact_orders").fetchone()[0]
print(last)                                    # '2026-02-02'
```

`--since` is inclusive ("on or after"), so the next run starts the day after
`MAX(order_date)`: read the watermark, add a day, pass it in. That is the whole
incremental pattern. Re-running the *same* `--since` sends the same rows again
and the upsert absorbs them — zero rows comes from moving the watermark forward,
not from running twice.

### Exercise 4.7 · Gate {: #answer-4-7 }

Refuse negative amounts:

```python
if (clean["amount"] < 0).any():
    log.error("negative amounts present")
    return 1
```

### Exercise 4.8 · Stretch, index {: #answer-4-8 }

```python
conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_date ON fact_orders (order_date)")
print(
    conn.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM fact_orders WHERE order_date = '2026-01-03'"
    ).fetchall()
)
# before: [..., 'SCAN fact_orders']
# after:  [..., 'SEARCH fact_orders USING INDEX idx_orders_date (order_date=?)']
```

`EXPLAIN QUERY PLAN` is the honest way to answer "did the index help?": it shows
what SQLite will do, without waiting for a big table. `SCAN` reads every row;
`SEARCH ... USING INDEX` goes straight to the ones that match. On fifteen rows
you will not feel the difference — that is the point.

## The one-paragraph summary

A pipeline is **read → clean text → cast types → dedupe → validate with named reasons → join → derive → aggregate → upsert → log**. It must be safe to run twice, must fail loudly and non-zero on bad data, must write rejects somewhere a human can read, and must leave a log with timestamps. Everything else is detail.
