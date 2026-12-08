# Part 3 · pandas: the workhorse

Pure Python is fine for a few thousand rows. For real work — join, clean, group, aggregate, reshape — you want pandas: a library that stores a table efficiently and gives you one-line operations over whole columns.

The shift in thinking is this: **stop looping over rows, start describing operations on columns.**

## 3.1 Installing and importing

```bash
pip install pandas pyarrow
```

```python
import pandas as pd
```

`pd` is a universal convention. Use it; every answer on the internet does.

> [!NOTE]
> This course targets **pandas 3.x** (released January 2026; examples run on 3.1). If you have pandas 2.x, almost everything here is identical. Section 3.16 covers the differences that matter.

## 3.2 Series and DataFrame

A **Series** is one column. A **DataFrame** is a table: named columns, each holding a Series, plus an index (row labels).

```python
import pandas as pd

df = pd.DataFrame(
    {
        "order_id": ["1001", "1002", "1003"],
        "amount": [25.0, 130.5, 1200.0],
        "country": ["UK", "US", "US"],
    }
)

print(df)
print(df.shape)         # (3, 3)  rows, columns
print(df.columns)       # Index(['order_id', 'amount', 'country'], dtype='str')
print(df.dtypes)
print(df.head(2))       # first 2 rows
```

```text
  order_id  amount country
0     1001    25.0      UK
1     1002   130.5      US
2     1003  1200.0      US
(3, 3)
```

`df.info()` gives you dtypes and non-null counts in one shot — the first thing to run on any new dataset.

## 3.3 Reading files

```python
orders = pd.read_csv("data/raw/orders.csv", dtype="string")
```

That one line replaces the whole open/reader/convert dance. The arguments worth knowing:

| Argument | Why |
| --- | --- |
| `dtype="string"` | read **everything** as text, then cast on purpose. Stops leading zeros vanishing |
| `usecols=[...]` | load only the columns you need (memory, clarity) |
| `nrows=1000` | peek at a big file while developing |
| `sep=";"` | European Excel exports |
| `na_values=["", "N/A", "NULL", "-"]` | tell pandas what "missing" looks like in this source |
| `parse_dates=["order_date"]` | parse dates on load (otherwise use `pd.to_datetime`) |
| `encoding="utf-8-sig"` | files saved from Excel with a BOM |

```python
peek = pd.read_csv("data/raw/orders.csv", dtype="string", usecols=["order_id", "amount"], nrows=3)
print(peek)
```

```text
  order_id    amount
0     1001     25.00
1     1002    130.50
2     1003  1,200.00
```

Other readers follow the same pattern: `read_excel`, `read_json`, `read_parquet`, `read_sql` (Part 4).

## 3.4 Selecting and filtering

```python
print(df["amount"])              # one column, as a Series
print(df[["order_id", "amount"]])  # several columns, as a DataFrame
```

Filtering uses a **boolean mask**: a column of True/False, one per row.

```python
print(df["amount"] > 100)                  # 0 False, 1 True, 2 True
print(df[df["amount"] > 100])              # only matching rows
print(df.loc[df["amount"] > 100, ["order_id", "amount"]])   # rows AND columns
```

Combine conditions with `&` (and), `|` (or), `~` (not) — and **wrap each condition in brackets**, because `&` binds tighter than `>`:

```python
mask = (df["amount"] > 100) & (df["country"] == "US")
print(df[mask])
```

`df.query("...")` is a readable alternative when the expression is simple:

```python
print(df.query("amount > 100 and country == 'US'"))
```

> [!WARNING]
> `and`/`or`/`not` do not work on masks. Use `&`, `|`, `~`, each condition in its own brackets. This is the single most common pandas error message you will see: *"The truth value of a Series is ambiguous."*

## 3.5 Adding and changing columns

Assignment works on whole columns, instantly:

```python
df["amount_pence"] = (df["amount"] * 100).round().astype("int64")
df["is_large"] = df["amount"] > 100
df["country"] = df["country"].str.upper()
```

`np.where` (or a comprehension for small frames) does if/else per row:

```python
import numpy as np

df["tier"] = np.where(df["amount"] > 1000, "gold", "standard")
```

## 3.6 Types: the part that saves you

Everything you read is text. Cast it deliberately, and decide up front what happens to values that will not convert.

```python
orders["amount"] = pd.to_numeric(
    orders["amount"].str.replace(",", "", regex=False).str.strip(),
    errors="coerce",           # unparseable -> NaN instead of raising
)
orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
```

`errors="coerce"` gives you `NaN` / `NaT` for values that fail. That is usually what you want in ETL — not because you ignore them, but because you want to **count and report** them rather than crash on row 3.

```python
print(orders["amount"].isna().sum())      # how many failed
```

Converting a whole frame's dtypes at the end, for storage:

```python
df["amount_pence"] = df["amount_pence"].astype("int64")
df["note"] = df["note"].astype("string")
```

> [!IMPORTANT]
> Integer columns with missing values need pandas' nullable `Int64` (capital I). Plain `int64` cannot hold `NaN`, so pandas silently converts the column to float — and `1001` becomes `1001.0`.

## 3.7 Text operations with `.str`

`.str` gives you the string methods from Part 1, applied to a whole column at once:

```python
orders["currency"] = orders["currency"].str.strip().str.upper()
orders["customer_id"] = orders["customer_id"].str.strip()

print(orders["country"].str.contains("U"))        # True/False per row
print(orders["country"].isin(["UK", "US"]))     # membership test
print(orders["name"].str.len())
print(orders["customer_id"].str[:2])               # first two characters
```

Chaining works because each `.str` call returns a new Series. There is no `inplace`; you assign the result.

## 3.8 Missing values

```python
print(df["amount"].isna())          # True where missing
print(df["amount"].notna())
print(df.dropna(subset=["amount"]))     # drop rows missing a required field
print(df["country"].fillna("UNKNOWN"))
```

Decide the policy per column, and write it down:

- **Required** (`order_id`, `amount`, `order_date`): missing means the row is rejected.
- **Optional** (`discount_code`): fill with a default, or leave null.
- **Unknown but useful** (`country`): fill with `"UNKNOWN"` so totals still add up.

## 3.9 Duplicates

```python
print(df.duplicated(subset=["order_id"]).sum())     # how many repeats

df = df.drop_duplicates(subset=["order_id"], keep="last")
```

`keep="last"` says "the newest version of the row is the truth" — the usual choice when a system sends corrections. Whichever you pick, write a comment saying why; future-you will ask.

## 3.10 Joining tables (merge)

This is the pandas superpower, and the closest thing to SQL you will do all day.

Two tables, one shared column, one result. `1007` points at `C999`, which does not exist, so its `country` comes back empty — that is how you spot a broken reference:

<figure class="fig">
<svg viewBox="0 0 420 322" role="img" aria-label="Two tables, orders and customers, merged on customer_id into one table. Order 1007 references C999, which is missing from customers, so its country is blank.">
  <defs>
    <marker id="f2a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path class="arrowhead" d="M0 0 L10 5 L0 10 Z"/>
    </marker>
  </defs>
  <rect class="step" x="10" y="6" width="190" height="102" rx="10"/>
  <text class="t" x="24" y="29">orders</text>
  <text class="mono" x="24" y="52">1001  C001</text>
  <text class="mono" x="24" y="71">1004  C004</text>
  <text class="mono" x="24" y="90">1007  C999</text>
  <rect class="step" x="220" y="6" width="190" height="102" rx="10"/>
  <text class="t" x="234" y="29">customers</text>
  <text class="mono" x="234" y="52">C001  UK</text>
  <text class="mono" x="234" y="71">C004  UK</text>
  <text class="mono" x="234" y="90">C002  US</text>
  <text class="s" x="210" y="130" text-anchor="middle">merge on customer_id · how="left"</text>
  <path class="arrow" d="M210 138 V160" marker-end="url(#f2a)"/>
  <rect class="box" x="10" y="168" width="400" height="146" rx="10"/>
  <text class="t" x="26" y="192">merged</text>
  <text class="mono" x="26" y="216">1001  C001  UK</text>
  <text class="mono" x="26" y="235">1004  C004  UK</text>
  <text class="mono" x="26" y="254">1007  C999  —</text>
  <text class="s" x="26" y="280">no match: country is NaN, so the row is a referential</text>
  <text class="s" x="26" y="298">integrity problem — reject it, do not guess a country.</text>
</svg>
<figcaption>A left join keeps every order and attaches the customer where it exists. Blank cells on the right are not a formatting bug — they are the data telling you something.</figcaption>
</figure>

```python
orders = orders.merge(
    customers[["customer_id", "name", "country"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)
```

| Part | Meaning |
| --- | --- |
| `on=` | the key column(s) in both tables |
| `how="left"` | keep all orders, attach customer info where it exists |
| `how="inner"` | keep only rows with a match on both sides |
| `how="outer"` | keep everything from both sides |
| `validate="many_to_one"` | **assert** each order matches at most one customer; raises if the lookup table has duplicate keys |

That last argument is worth the habit on its own: it turns a silent row explosion into a loud error.

```python
print(orders["name"].isna().sum())      # orders whose customer was not found
```

Unmatched left-join rows get `NaN` in the right-hand columns. That is how you find referential integrity problems — order `1007` points at `C999`, which does not exist.

## 3.11 Grouping and aggregating

Group by one or more columns, then compute per group:

```python
summary = (
    clean.groupby(["order_month", "country"], as_index=False)
    .agg(orders=("order_id", "count"), revenue=("amount", "sum"))
    .sort_values(["order_month", "revenue"], ascending=[True, False])
)
summary["revenue"] = summary["revenue"].round(2)
```

```text
  order_month country  orders  revenue
1     2026-01      US       7  1630.45
0     2026-01      UK       7   332.45
2     2026-02      US       1    87.49
```

`agg(new_name=("column", "function"))` is the syntax to memorise. The functions you need: `count`, `sum`, `mean`, `min`, `max`, `nunique` (distinct count), `median`.

`as_index=False` keeps the group keys as ordinary columns instead of putting them in the index. Use it when the result is going to a file or a database.

For a cross-tab view, `pivot_table` is a one-liner:

```python
print(people.pivot_table(index="country", values="amount", aggfunc="sum"))
```

## 3.12 Sorting

```python
df = df.sort_values("amount", ascending=False)
df = df.sort_values(["country", "amount"], ascending=[True, False])
print(df.nlargest(3, "amount"))      # top 3 by a column
```

## 3.13 Writing results

```python
clean.to_csv("data/out/orders_clean.csv", index=False)
clean.to_parquet("data/out/orders_clean.parquet", index=False)
clean.to_excel("data/out/orders_clean.xlsx", index=False)   # needs openpyxl
```

- `index=False` stops pandas writing its row numbers as an unnamed first column. You almost always want it.
- **CSV** is universal, human-readable, and loses types (everything becomes text again).
- **Parquet** keeps types, is far smaller and faster, and is what you should use between steps in a pipeline. One `pip install pyarrow` and it just works.
- **Excel** is for humans. Never use it as a pipeline's internal format.

## 3.14 The full cleaning script

This is the whole transform, start to finish, on the messy dataset from Part 2. Read it once, then read it again — this pattern is the core of the job.

```python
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
```

Real output, unedited:

```text
dropped 1 duplicate rows
clean=15 rejects=4
  order_id        reject_reason
0     1004   amount_not_numeric
1     1006  missing_customer_id
2     1008   date_not_parseable
3     1007     unknown_customer
  order_month country  orders  revenue
1     2026-01      US       7  1630.45
0     2026-01      UK       7   332.45
2     2026-02      US       1    87.49
```

Twenty rows in, fifteen usable, four rejected with a reason, one duplicate resolved, one summary table out. Every reject has a name, so someone can fix the source system instead of guessing.

> [!TIP]
> Note the shape of the whole thing: **read → tidy text → cast types → dedupe → split on rules → join → derive → aggregate → write**. Most pipelines you meet are this, with more steps.

## 3.15 Parsing dates is where truth goes to die

`pd.to_datetime` guesses American month-first order when a date is ambiguous. Watch what that does:

```python
import pandas as pd

s = pd.Series(["05/01/2026", "12/01/2026"], dtype="string")
print("explicit :", pd.to_datetime(s, format="%d/%m/%Y").dt.date.tolist())
print("guessing :", pd.to_datetime(s, errors="coerce").dt.date.tolist())
```

```text
explicit : [datetime.date(2026, 1, 5), datetime.date(2026, 1, 12)]
guessing : [datetime.date(2026, 5, 1), datetime.date(2026, 12, 1)]
```

Same input. `05/01/2026` became **1 May** instead of **5 January**, silently, with no error. If your source is `DD/MM/YYYY`, always pass the format:

```python
pd.to_datetime(col, format="%d/%m/%Y", errors="coerce")
```

ISO dates (`2026-01-05`) are unambiguous and why everyone standardises on them. Other useful pieces:

```python
clean["order_date"].dt.year
clean["order_date"].dt.to_period("M")     # 2026-01
clean["order_date"].dt.date               # drop the time
(clean["shipped_date"] - clean["order_date"]).dt.days   # differences
pd.Timestamp("2026-01-01")                # a single date
```

## 3.16 pandas 3: what changed and why it matters

pandas 3.0 (January 2026) made two changes that affect everyday code:

**1. Text columns have their own `str` dtype.** `df["name"].dtype` is now `str`, not `object`. A `str` column can only hold text or missing values, so putting a number in it raises an error instead of quietly creating a mixed column. Check text columns with `pd.api.types.is_string_dtype(df[col])` rather than comparing to `object`.

**2. Copy-on-Write is the only behaviour.** Every filter or selection gives you something that behaves like a copy. Chained assignment — the classic `df["a"][mask] = 1` — now silently does nothing. Assign in one step instead:

```python
df.loc[mask, "a"] = 1          # right
df["a"][mask] = 1              # does nothing in pandas 3
```

The good news: `SettingWithCopyWarning` is gone, and you can stop sprinkling `.copy()` everywhere.

## 3.17 Habits that keep pandas fast

| Do | Do not |
| --- | --- |
| Vectorise: `df["a"] * 2` | `for i, row in df.iterrows():` — 100× slower and easy to corrupt |
| Filter early: `read_csv(usecols=...)` | Load 80 columns to use 4 |
| Cast to the smallest sensible dtype | Leave everything as `object` |
| Use Parquet between steps | Re-parse CSVs at every stage |
| `df["a"].to_numpy()` for maths-heavy loops | Row-by-row Python on a DataFrame |

For anything that does not fit in memory, look at **Polars** (multi-core, lazy, streaming) or **DuckDB** (SQL directly on Parquet/CSV files). Both are drop-in-ish for the pandas you learn here, and both are covered in Part 6.

## 3.18 Exercises

Using `data/raw/orders.csv` and `customers.csv`:

1. **Profile.** How many rows, how many distinct customers, what is the date range? [Sketch](#answer-3-1)
2. **Currency.** After cleaning, how many distinct currencies are there, and what are they? Why is this a red flag if the answer is more than one? [Sketch](#answer-3-2)
3. **Revenue per customer.** Produce `name, orders, revenue` sorted by revenue, highest first. [Sketch](#answer-3-3)
4. **Big spenders.** List customers whose total revenue is above 500. [Sketch](#answer-3-4)
5. **Monthly.** Revenue per calendar month across all customers. [Sketch](#answer-3-5)
6. **Rejects.** Produce a table of reject reason → count, so a support person can see what is broken at the source. [Sketch](#answer-3-6)
7. **Quality gate.** Write the reject rate as a percentage and raise `ValueError` if it is over 10%. [Sketch](#answer-3-7)
8. **Stretch.** Add a `days_since_signup` column by joining `signup_date` and subtracting from the order date. [Sketch](#answer-3-8)

## 3.19 Errors you will hit

| Message | Meaning |
| --- | --- |
| `KeyError: 'Column not found'` | Column name typo, or you already renamed it. Print `df.columns` |
| *The truth value of a Series is ambiguous* | You used `and`/`or` on a mask instead of the bitwise operators |
| `ValueError: Cannot convert non-finite values` | Casting a column containing `NaN` to `int`; use `Int64` or fill first |
| `MergeError: ... not unique` | `validate=` caught duplicate keys in the lookup table. Good — fix the lookup |
| `AttributeError: 'str' object has no attribute 'str'` | You applied `.str` to a non-text column, or forgot the column selection |
| `ChainedAssignmentError` | pandas 3: a two-step assignment changed nothing; assign with `df.loc[mask, "col"] = value` |
