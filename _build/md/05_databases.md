# Part 4 · Databases: loading without corrupting

A CSV is a file. A database is a service that indexes, enforces rules, and lets many things read it at once. The final `L` in ETL is usually a database, and the difference between a beginner's load and a professional one is one word: **idempotency** — running the job twice must give the same result as running it once.

This part uses **SQLite**: a complete SQL database in a single file, built into Python, no server to install. Everything you learn transfers to Postgres, MySQL, Snowflake and BigQuery.

## 4.1 Why not just write another CSV?

| | CSV | Database |
| --- | --- | --- |
| Types | all text, again | enforced |
| Query | load the whole file | `SELECT ... WHERE` in milliseconds |
| Concurrent readers | none | fine |
| Duplicate protection | none | primary key refuses them |
| Partial failure | half-written file | transaction rolls back |

That last point matters most. If a load crashes halfway, a transaction leaves the table exactly as it was. A half-written CSV is a mystery for the next person.

## 4.2 SQLite in ten lines

```python
import sqlite3

conn = sqlite3.connect("data/warehouse.db")     # creates the file if needed
conn.execute(
    """
    CREATE TABLE IF NOT EXISTS fact_orders (
        order_id    TEXT PRIMARY KEY,
        customer_id TEXT NOT NULL,
        country     TEXT,
        order_date  TEXT NOT NULL,
        amount      REAL NOT NULL,
        loaded_at   TEXT NOT NULL
    )
    """
)
conn.execute(
    "INSERT INTO fact_orders (order_id, customer_id, country, order_date, amount, loaded_at) VALUES (?, ?, ?, ?, ?, ?)",
    ("1001", "C001", "UK", "2026-01-02", 25.0, "2026-11-29T19:00:00+00:00"),
)
conn.commit()
conn.close()
```

You can open `data/warehouse.db` with a tool like DB Browser for SQLite and look at it. It is a normal file.

SQLite types are simple: `TEXT`, `INTEGER`, `REAL`, `BLOB`. Dates go in as ISO-format `TEXT` (`2026-01-02`), which sorts correctly as a string — which is why ISO dates are the universal standard.

## 4.3 What the DDL is telling you

`CREATE TABLE` is where you encode your assumptions, and the database then enforces them for you:

| Piece | Means |
| --- | --- |
| `PRIMARY KEY` | unique and not null. **This is your duplicate protection** |
| `NOT NULL` | the load fails instead of storing a null |
| `TEXT`, `REAL` | the type everything is checked against |
| `REFERENCES` | foreign key (SQLite needs `PRAGMA foreign_keys = ON` to enforce it) |

Prefer `order_id TEXT PRIMARY KEY` over trusting your code to deduplicate. Constraints are code that cannot be forgotten.

## 4.4 Inserting many rows

One `execute` per row is slow. `executemany` with a list of tuples is the norm:

```python
rows = [
    (r.order_id, r.customer_id, r.country, r.order_date.date().isoformat(), float(r.amount), run_ts)
    for r in clean.itertuples(index=False)
]

conn.executemany(UPSERT, rows)
conn.commit()
```

`itertuples()` is the acceptable way to walk a DataFrame row by row — it is much faster than `iterrows()`, and it is fine for the moment you hand rows to a database driver.

## 4.5 Upsert: the most important SQL you will write

A plain `INSERT` fails on a duplicate primary key. An **upsert** means "insert, or update if it already exists":

```sql
INSERT INTO fact_orders (order_id, customer_id, country, order_date, amount, loaded_at)
VALUES (?, ?, ?, ?, ?, ?)
ON CONFLICT(order_id) DO UPDATE SET
    customer_id = excluded.customer_id,
    country     = excluded.country,
    order_date  = excluded.order_date,
    amount      = excluded.amount,
    loaded_at   = excluded.loaded_at;
```

`excluded` is the row you tried to insert. This single statement makes the load idempotent: run it once or five times, the table ends up the same, with `loaded_at` showing the latest run.

Verified behaviour (this is real output from the script in 4.10):

```text
loaded 15 rows, table now holds 15
after second load: 15 rows (same as before: True)
```

> [!IMPORTANT]
> "Delete the table and reload" is not idempotency, it is a maintenance window. Use an upsert, or load into a staging table and `MERGE`/swap. Your future on-call self will thank you.

## 4.6 Reading data back with pandas

```python
import pandas as pd

print(pd.read_sql_query(
    """
    SELECT country, COUNT(*) AS orders, ROUND(SUM(amount), 2) AS revenue
    FROM fact_orders
    GROUP BY country
    ORDER BY revenue DESC
    """,
    conn,
))
```

```text
  country  orders  revenue
0      US       8  1717.94
1      UK       7   332.45
```

`read_sql_query` returns a DataFrame, so everything from Part 3 applies immediately. This is how you check a load went in correctly — not by trusting the log line that said "success".

Part 5.3 wraps exactly this into `query.py`, a small script you can point at any warehouse file you build. Open `data/warehouse.db` in a tool like DB Browser for SQLite and you can see the same rows with your eyes.

## 4.7 Parameterised queries, always

```python
conn.execute("SELECT amount FROM t WHERE id = ?", ("2",))
```

Never build SQL with f-strings:

```python
# NEVER do this
conn.execute(f"SELECT * FROM orders WHERE customer = '{name}'")
```

If `name` is `O'Brien` the query breaks; if it is `'; DROP TABLE orders; --` you have a very bad day. The `?` placeholder lets the driver escape values safely. Every database driver has this (`%s` for Postgres, named params elsewhere).

## 4.8 Incremental loads: the watermark

Reloading 10 million rows every night is wasteful. Instead, remember how far you got:

```python
watermark = conn.execute("SELECT MAX(order_date) FROM fact_orders").fetchone()[0]
print(watermark)      # '2026-02-02'

new_rows = clean[clean["order_date"] > pd.Timestamp(watermark)]
```

That value is the **high-water mark**. Variations you will meet:

- **Timestamp watermark** (`MAX(loaded_at)` or a `last_updated` column) when records can change after insertion.
- **A control table** (`etl_control(job_name, last_run)`) so the state is explicit and auditable.
- **Idempotent full reload** for small dimensions — simpler and often the right answer.

> [!WARNING]
> Watermarks and late-arriving data fight each other. If a row for last Tuesday shows up today and your filter is `> watermark`, you will never load it. Either use `>=` with an upsert, or re-process a rolling window (e.g. the last 7 days) every run.

## 4.9 Connections, transactions, and closing

```python
conn = sqlite3.connect(DB)
try:
    conn.execute(DDL)
    conn.executemany(UPSERT, rows)
    conn.commit()          # nothing is durable until this
    return len(rows)
finally:
    conn.close()           # always, even if the load blew up
```

- `commit()` ends the transaction. Before it, changes are invisible to others and lost if the process dies.
- `finally` is the exception-safe place for `close()`.
- For real databases you get a connection pool; for a script, one connection per run is fine.

## 4.10 A lesson I learned the hard way while writing this

The first version of this course's scripts created the table like this:

```sql
CREATE TABLE IF NOT EXISTS fact_orders ( ... );
```

Then I changed the table to add a `country` column and re-ran. The script crashed:

```text
sqlite3.OperationalError: table fact_orders has no column named country
```

`IF NOT EXISTS` means *"if a table with this name exists, do nothing at all"*. It does **not** mean "make the table look like this". The old table was still there, without the new column.

This is **schema drift**, and it is one of the most common production failures in data engineering. The fixes, in increasing order of seriousness:

1. Delete the dev database and recreate it while you are still developing.
2. Write explicit `ALTER TABLE ... ADD COLUMN` steps that are safe to re-run.
3. Use a migration tool (Alembic, dbt, your warehouse's migration system) so schema changes are versioned and applied in order.

Whichever you pick: the schema is part of the code, so it belongs in version control, not in someone's memory.

## 4.11 Indexes, briefly

A primary key is indexed automatically. Add an index on the columns people filter by:

```sql
CREATE INDEX IF NOT EXISTS idx_fact_orders_date ON fact_orders (order_date);
```

That turns a full-table scan into a lookup. Add indexes for the queries that run often; every index also slows down inserts slightly, so do not index everything.

## 4.12 The SQL you actually need

You do not need to be a SQL expert to do ETL, but you need these six shapes:

```sql
-- filter
SELECT * FROM fact_orders WHERE country = 'UK';

-- aggregate
SELECT country, COUNT(*) AS n, SUM(amount) AS revenue
FROM fact_orders GROUP BY country;

-- aggregate with a condition
SELECT country, SUM(amount) AS revenue
FROM fact_orders WHERE order_date >= '2026-01-01' GROUP BY country;

-- join
SELECT o.order_id, c.name
FROM fact_orders o JOIN dim_customers c ON c.customer_id = o.customer_id;

-- find rows with no match (referential integrity check)
SELECT o.order_id FROM fact_orders o
LEFT JOIN dim_customers c ON c.customer_id = o.customer_id
WHERE c.customer_id IS NULL;

-- inspect
SELECT * FROM fact_orders ORDER BY order_date DESC LIMIT 10;
```

If you can read those, you can read most pipelines.

## 4.13 Moving beyond SQLite

SQLite is perfect for learning, local analysis, and small tools. When several processes or people need to write at once, you move to a server database:

| Target | Python package | Notes |
| --- | --- | --- |
| PostgreSQL | `psycopg` (v3) | the default serious choice; `ON CONFLICT` works the same |
| MySQL / MariaDB | `pymysql`, `mysql-connector-python` | `INSERT ... ON DUPLICATE KEY UPDATE` instead |
| SQL Server | `pyodbc` | `MERGE` instead of `ON CONFLICT` |
| Snowflake / BigQuery / Databricks | `snowflake-connector-python`, `google-cloud-bigquery`, `databricks-sql-connector` | warehouse-specific SQL; still the same pattern |
| Anything, uniformly | `SQLAlchemy` | one API over many databases; also what pandas' `to_sql` uses |

```python
# Postgres, with psycopg 3
import psycopg

with psycopg.connect("host=localhost dbname=analytics user=etl password=...") as conn:
    with conn.cursor() as cur:
        cur.executemany(UPSERT.replace("?", "%s"), rows)   # note the placeholder
```

And for analysing files locally without a server at all, **DuckDB** is often the best tool: it runs SQL directly on Parquet and CSV, from Python, with no loading step.

```python
import duckdb

print(duckdb.sql("SELECT country, SUM(amount) FROM 'data/out/orders_clean.parquet' GROUP BY 1"))
```

## 4.14 Exercises

1. **Create and load.** Load `orders_clean.parquet` into a `fact_orders` table in a fresh `warehouse.db`. [Sketch](#answer-4-1)
2. **Idempotency.** Run the load twice and prove the row count did not change. [Sketch](#answer-4-2)
3. **Correction.** Change one order's amount in the source, re-run, and confirm the warehouse updated rather than duplicated. [Sketch](#answer-4-3)
4. **Dimension table.** Create `dim_customers(customer_id PRIMARY KEY, name, country, signup_date)` and load it. [Sketch](#answer-4-4)
5. **Integrity check.** Write the `LEFT JOIN ... WHERE NULL` query to find orders whose customer is missing. [Sketch](#answer-4-5)
6. **Watermark.** Add a `--since` filter and prove a second run loads zero rows. [Sketch](#answer-4-6)
7. **Gate.** Refuse to load (and exit non-zero) if any `amount` in the frame is negative. [Sketch](#answer-4-7)
8. **Stretch.** Add `CREATE INDEX` on `order_date` and compare a date-filtered query before and after. [Sketch](#answer-4-8)

## 4.15 Errors you will hit

| Message | Meaning |
| --- | --- |
| `UNIQUE constraint failed` | You inserted a duplicate primary key — you need an upsert |
| `NOT NULL constraint failed` | A `None`/`NaN` reached a required column. Reject it earlier, with a reason |
| `no such table` | Wrong database file, or the DDL never ran |
| `table X has no column named Y` | Schema drift: the table exists with an older shape (see 4.10) |
| `database is locked` | Two writers on SQLite. One connection, or move to Postgres |
| `You can only execute one statement at a time` | Pass one statement per `execute` call |
