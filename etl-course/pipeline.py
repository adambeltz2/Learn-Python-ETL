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
