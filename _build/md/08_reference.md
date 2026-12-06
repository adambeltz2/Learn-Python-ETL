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

Short sketches for the exercises that have one obvious shape. There is always another way.

**Part 1.1** — print ids over 100:

```python
for o in orders:
    if o["amount"] > 100:
        print(o["order_id"])
```

**Part 1.3** — count per customer:

```python
counts = {}
for o in orders:
    counts[o["customer"]] = counts.get(o["customer"], 0) + 1
```

**Part 1.4** — pence to pounds:

```python
def pence_to_pounds(pence):
    return round(pence / 100, 2)
```

**Part 1.6** — dedupe and sort, two ways:

```python
sorted(set(["b", "a", "b", "c"]))                  # ['a', 'b', 'c']
sorted(dict.fromkeys(["b", "a", "b", "c"]))         # same, order-stable
```

**Part 2.1** — count rows without loading them:

```python
with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
    row_count = sum(1 for _ in csv.DictReader(f))
```

**Part 2.2** — total, ignoring unparseable:

```python
with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

total = sum(
    v for v in (parse_amount(r["amount"]) for r in rows) if v is not None
)
print(f"{total:.2f}")
```

**Part 2.5** — guard on row count:

```python
if len(rows) < 10:
    raise ValueError(f"orders.csv has only {len(rows)} rows - expected at least 10")
```

**Part 3.3** — revenue per customer:

```python
(
    clean.groupby(["customer_id", "name"], as_index=False)
    .agg(orders=("order_id", "count"), revenue=("amount", "sum"))
    .sort_values("revenue", ascending=False)
)
```

**Part 3.6** — rejects by reason:

```python
rejects.groupby("reject_reason").size().reset_index(name="rows")
```

**Part 3.7** — quality gate:

```python
rate = len(rejects) / (len(clean) + len(rejects))
if rate > 0.10:
    raise ValueError(f"reject rate {rate:.0%} exceeds 10%")
```

**Part 4.5** — integrity check:

```sql
SELECT o.order_id
FROM fact_orders o
LEFT JOIN dim_customers c ON c.customer_id = o.customer_id
WHERE c.customer_id IS NULL;
```

**Part 4.7** — refuse negative amounts:

```python
if (clean["amount"] < 0).any():
    log.error("negative amounts present")
    return 1
```

## The one-paragraph summary

A pipeline is **read → clean text → cast types → dedupe → validate with named reasons → join → derive → aggregate → upsert → log**. It must be safe to run twice, must fail loudly and non-zero on bad data, must write rejects somewhere a human can read, and must leave a log with timestamps. Everything else is detail.
