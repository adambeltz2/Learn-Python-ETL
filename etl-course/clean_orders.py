from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("data/raw")
OUT = Path("data/out")
OUT.mkdir(parents=True, exist_ok=True)

# 1. read everything as text, then cast deliberately
orders = pd.read_csv(RAW / "orders.csv", dtype="string")

# 2. tidy up text
orders = orders.rename(columns={"cust_id": "customer_id"})
for col in ["order_id", "customer_id", "currency"]:
    orders[col] = orders[col].str.strip()
orders["currency"] = orders["currency"].str.upper()

# 3. cast the numbers and dates
orders["amount"] = pd.to_numeric(
    orders["amount"].str.replace(",", "", regex=False).str.strip(),
    errors="coerce",
)
orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")

# 4. de-duplicate: the last row for an order_id wins
before = len(orders)
orders = orders.drop_duplicates(subset=["order_id"], keep="last")
print(f"dropped {before - len(orders)} duplicate rows")

# 5. split good rows from rejects, with a reason for each
conditions = [
    orders["order_id"].isna(),
    orders["customer_id"].isna(),
    orders["amount"].isna(),
    orders["order_date"].isna(),
]
reasons = [
    "missing_order_id",
    "missing_customer_id",
    "amount_not_numeric",
    "date_not_parseable",
]
orders["reject_reason"] = np.select(conditions, reasons, default="")

rejects = orders[orders["reject_reason"] != ""].copy()
clean = orders[orders["reject_reason"] == ""].drop(columns="reject_reason")

# 6. join to customers
customers = pd.read_csv(RAW / "customers.csv", dtype="string")
clean = clean.merge(
    customers[["customer_id", "name", "country"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)

unknown = clean["name"].isna()
rejects = pd.concat(
    [rejects, clean[unknown].assign(reject_reason="unknown_customer")],
    ignore_index=True,
)
clean = clean[~unknown].copy()

print(f"clean={len(clean)} rejects={len(rejects)}")
print(rejects[["order_id", "reject_reason"]])

# 7. derive new columns
clean["order_month"] = clean["order_date"].dt.to_period("M").astype("string")

# 8. aggregate
summary = (
    clean.groupby(["order_month", "country"], as_index=False)
    .agg(orders=("order_id", "count"), revenue=("amount", "sum"))
    .sort_values(["order_month", "revenue"], ascending=[True, False])
)
summary["revenue"] = summary["revenue"].round(2)
print(summary)

# 9. write the outputs
clean.to_parquet(OUT / "orders_clean.parquet", index=False)
summary.to_csv(OUT / "revenue_by_month_country.csv", index=False)
rejects.to_csv(OUT / "orders_rejects.csv", index=False)
