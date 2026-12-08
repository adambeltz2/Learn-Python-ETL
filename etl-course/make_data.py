"""Create a small, deliberately messy set of CSV files to practise on."""
import csv
from datetime import date, timedelta
from pathlib import Path

RAW = Path("data/raw")
RAW.mkdir(parents=True, exist_ok=True)

customers = [
    {"customer_id": "C001", "name": "Ada Lovelace", "country": "UK", "signup_date": "2024-01-15"},
    {"customer_id": "C002", "name": "Grace Hopper", "country": "US", "signup_date": "2023-11-02"},
    {"customer_id": "C003", "name": "Katherine Johnson", "country": "US", "signup_date": "2025-03-19"},
    {"customer_id": "C004", "name": "Alan Turing", "country": "UK", "signup_date": "2022-06-30"},
]

orders = [
    # order_id, cust_id, order_date, amount, currency
    ("1001", "C001", "2026-01-02", "25.00", "GBP"),
    ("1002", "C002", "2026-01-02", "130.50", "GBP"),
    ("1003", "C003", "2026-01-03", "1,200.00", "GBP"),
    ("1003", "C003", "2026-01-03", "1250.00", "GBP"),   # duplicate id, corrected amount
    ("1004", "C004", "2026-01-03", "", "GBP"),          # missing amount
    ("1005", " C002 ", "2026-01-04", "64.99", "gbp"),   # padded id, lowercase currency
    ("1006", "", "2026-01-04", "10.00", "GBP"),         # missing customer
    ("1007", "C999", "2026-01-04", "77.10", "GBP"),     # unknown customer
    ("1008", "C001", "2026-13-45", "15.00", "GBP"),     # impossible date
    ("1009", "C001", "2026-01-05", " 42.50 ", "GBP"),   # padded number
]

# a handful of clean rows so the dataset is big enough to aggregate
start = date(2026, 1, 6)
for i in range(10):
    orders.append(
        (
            str(1010 + i),
            ["C001", "C002", "C003", "C004"][i % 4],
            (start + timedelta(days=i * 3)).isoformat(),
            f"{19.99 + i * 7.5:.2f}",
            "GBP",
        )
    )

with open(RAW / "customers.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["customer_id", "name", "country", "signup_date"])
    writer.writeheader()
    writer.writerows(customers)

with open(RAW / "orders.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["order_id", "cust_id", "order_date", "amount", "currency"])
    writer.writerows(orders)

print(f"wrote {(RAW / 'orders.csv').as_posix()} ({len(orders)} rows)")
