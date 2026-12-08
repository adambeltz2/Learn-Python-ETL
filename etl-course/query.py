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
