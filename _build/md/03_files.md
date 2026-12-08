# Part 2 · Files, formats, and failing gracefully

Real data does not arrive as variables you typed. It arrives as files: CSV exports, JSON from an API, spreadsheets someone emailed. This part is about getting those files into Python, getting results back out, and making sure a broken file produces a clear complaint instead of a silently wrong number.

## 2.1 Where your program thinks it is

When you run `python3 part2.py`, relative paths like `"data/raw/orders.csv"` are resolved from the folder you ran the command in — not from where the file lives. That is the number one reason "it works in my terminal but not in the scheduler".

```python
from pathlib import Path

print(Path.cwd())        # the folder Python is running in
```

Two habits fix this permanently:

1. Run scripts from the project root, always.
2. Build paths from the script's own location, so it does not matter where it is run from:

```python
from pathlib import Path

BASE = Path(__file__).parent      # the folder containing this script
RAW = BASE / "data" / "raw"
OUT = BASE / "data" / "out"
```

## 2.2 pathlib: paths as objects

`pathlib.Path` replaces string-joining paths with something that works on Windows, macOS and Linux. Learn these nine things and you are done:

```python
from pathlib import Path

p = Path("data/raw/orders.csv")

print(p.name)            # orders.csv
print(p.stem)            # orders
print(p.suffix)          # .csv
print(p.parent)          # data/raw
print(p.exists())        # True or False

print(p.with_suffix(".parquet"))   # data/raw/orders.parquet
print(p.parent / "customers.csv")  # data/raw/customers.csv  - the / operator joins

Path("data/out/2026-01-05").mkdir(parents=True, exist_ok=True)

for path in Path("data/raw").glob("*.csv"):
    print(path.name, path.stat().st_size, "bytes")
```

`mkdir(parents=True, exist_ok=True)` means "make this whole chain of folders, and do not complain if it is already there". You will write it a thousand times.

> [!TIP]
> Never build paths by gluing strings (`folder + "/" + name`). It breaks on Windows and with spaces. Use `Path(folder) / name`.

## 2.3 Reading a CSV with the standard library

A CSV is text: one line per row, commas between fields. `csv.DictReader` turns each line into a dictionary, using the first line as the key names. That should feel familiar from Part 1 — a list of dicts is a table.

```python
import csv

with open("data/raw/orders.csv", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(row)
```

Each `row` looks like `{'order_id': '1001', 'cust_id': 'C001', 'order_date': '2026-01-02', 'amount': '25.00', 'currency': 'GBP'}`.

Three things to notice:

- **Every value is a string.** `'25.00'`, not `25.0`. Converting is your job.
- The file is streamed: the loop reads one line at a time, so a 4 GB file works on a laptop.
- `with open(...)` closes the file even if something crashes inside the block. Always use `with`.

You can materialise the whole thing when the file is small enough:

```python
with open("data/raw/orders.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print(len(rows))     # 20
```

For a file with no header, use `csv.reader` and you get lists instead of dicts.

## 2.4 Writing a CSV

```python
import csv

rows = [
    {"order_id": "1001", "amount": "25.00"},
    {"order_id": "1002", "amount": "1200.50"},
]

with open("data/out/orders_copy.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["order_id", "amount"], extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
```

- `newline=""` is not optional on Windows; without it you get blank lines between rows.
- `encoding="utf-8"` keeps names like `Zoë` intact.
- `fieldnames` is the column order. A dict with keys you did not list raises `ValueError` unless you pass `extrasaction="ignore"` — a real error that costs everyone ten minutes once.

## 2.5 JSON

APIs speak JSON. It maps onto Python dicts and lists almost one to one.

```python
import json

payload = {"run_date": "2026-01-05", "rows_in": 20, "status": "ok"}

Path("data/out/run_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
loaded = json.loads(Path("data/out/run_summary.json").read_text(encoding="utf-8"))
print(loaded["rows_in"])     # 20
```

`dumps` = dict to string, `loads` = string to dict. `indent=2` makes it readable for humans, which matters when someone has to debug a run at 2am.

> [!NOTE]
> JSON has no date type and no `NaN`. Dates come out as strings and need `pd.to_datetime`; missing values are `null`, which becomes `None`. This is why "just load the JSON" is never quite the whole job.

## 2.6 try / except: handling the inevitable bad value

Some rows are broken. One broken row should not kill a 100,000-row job, and it should not be silently skipped either.

```python
def parse_amount(text):
    """Turn '1,200.50' into 1200.5, or None if it is not a number."""
    try:
        return float(str(text).replace(",", "").strip())
    except ValueError:
        return None


print(parse_amount("1,200.50"))   # 1200.5
print(parse_amount(""))           # None
print(parse_amount("n/a"))        # None
```

Rules that keep this honest:

1. **Catch the specific error** (`ValueError`, `KeyError`, `FileNotFoundError`), not `except Exception`, unless you are logging and re-raising.
2. **Return a sentinel** (`None`) or **raise** — never return `0` for a bad amount. Zero is a real number and will quietly ruin your totals.
3. `finally` runs whatever happens — use it to close a database connection.

```python
try:
    rows = load_rows()
except FileNotFoundError:
    rows = []          # no file today is not always a disaster
finally:
    conn.close()
```

## 2.7 raise: fail loudly at the boundary

When the *shape* of the input is wrong, stop immediately with a message someone can act on.

```python
required = {"order_id", "amount", "order_date"}
actual = set(rows[0].keys())

if not required.issubset(actual):
    raise ValueError(f"orders.csv is missing columns: {sorted(required - actual)}")
```

```text
ValueError: orders.csv is missing columns: ['order_date']
```

Check columns and non-emptiness at the start of the job. A pipeline that fails in four seconds with a clear message is a good pipeline; one that writes zeros all night is a bad one.

> [!IMPORTANT]
> A quiet `except: pass` is how data goes missing for six months. If you must ignore an error, log it, and put the row somewhere a human can look at it.

## 2.8 logging instead of print

`print` is for you, at your desk. `logging` is for anything that runs on a schedule: it timestamps every line, writes to stderr, and can be turned up or down without editing code.

```python
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
log = logging.getLogger(__name__)

log.info("read %d order rows", len(rows))
log.warning("could not parse amount %r", "n/a")
log.error("reject rate too high: %.0f%%", 21.4)
```

```text
2026-11-29 19:05:03,073 INFO    read 20 order rows
2026-11-29 19:05:03,074 WARNING could not parse amount 'n/a'
2026-11-29 19:05:03,075 ERROR   reject rate too high: 21%
```

Use `%d`/`%s` placeholders rather than f-strings in log calls — the message is only formatted if it is actually emitted.

Log at these moments: start and end of the run, row counts in and out, every rejected row group, and anything you had to guess.

## 2.9 Secrets are not code

Never paste a password into a `.py` file. Read it from the environment:

```python
import os

password = os.environ["DB_PASSWORD"]        # KeyError if unset: good, fail fast
host = os.environ.get("DB_HOST", "localhost")
```

Locally, put them in a `.env` file and load it with `python-dotenv`, and put `.env` in `.gitignore` before your first commit. Later, the scheduler or the platform injects them.

## 2.10 Data to practise on

Every remaining exercise in this course uses the same small, deliberately messy dataset. Save this as `make_data.py`, run it once, and you get `data/raw/orders.csv` and `data/raw/customers.csv`:

```python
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
```

```text
wrote data/raw/orders.csv (20 rows)
```

The mess is intentional and every kind of mess is a lesson:

| Row | What is wrong | The lesson |
| --- | --- | --- |
| 1003 twice | same id, different amount | duplicates happen; which one is truth? |
| 1004 | empty amount | missing is `None`, never `0` |
| 1005 | `" C002 "`, `"gbp"` | whitespace and casing are invisible until they break a join |
| 1006 | empty customer | required field missing |
| 1007 | `C999` not in customers | referential integrity |
| 1008 | `2026-13-45` | invalid date that looks fine |
| 1009 | `" 42.50 "` | padded numbers |

## 2.11 A full extract-and-write script

Putting it together — this reads, cleans the amounts, writes a clean file, and logs what happened. It is the shape every script you write from now on will have: **input, work, output, log**.

```python
import csv
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)

RAW = Path("data/raw")
OUT = Path("data/out")
OUT.mkdir(parents=True, exist_ok=True)


def parse_amount(text):
    try:
        return float(str(text).replace(",", "").strip())
    except ValueError:
        return None


with open(RAW / "orders.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

clean, rejects = [], []
for row in rows:
    amount = parse_amount(row["amount"])
    if amount is None:
        rejects.append(row)
    else:
        clean.append({**row, "amount": amount})

if not clean:
    raise ValueError("no usable rows - check the export")

with open(OUT / "orders_clean.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(clean[0].keys()))
    writer.writeheader()
    writer.writerows(clean)

log.info("read %d rows: %d clean, %d rejected", len(rows), len(clean), len(rejects))
```

```text
INFO read 20 rows: 19 clean, 1 rejected
```

That is a working ETL job — small, but every part is real. In Part 3, pandas does this in four lines and does the joining and aggregating too.

## 2.12 Exercises

1. **Count.** Print how many rows are in `orders.csv` without loading the file into a list. [Sketch](#answer-2-1)
2. **Total.** Sum the `amount` column, ignoring unparseable values, and print it to 2 decimals. [Sketch](#answer-2-2)
3. **Filter and write.** Write `data/out/uk_orders.csv` containing only rows where `currency` is GBP *and* the customer id starts with `C00`. [Sketch](#answer-2-3)
4. **Manifest.** Write a JSON file recording the run date, input filename, row count, and clean/reject counts. [Sketch](#answer-2-4)
5. **Checks.** Raise a clear `ValueError` if `orders.csv` has fewer than 10 rows, before doing any work. [Sketch](#answer-2-5)
6. **Bad path.** Run your script from a different folder and observe the `FileNotFoundError`. Then fix it with `BASE = Path(__file__).parent`. [Sketch](#answer-2-6)
7. **Stretch.** Point it at a JSON file instead (`json.load`), keeping the same clean/reject logic. [Sketch](#answer-2-7)

## 2.13 Traps that will actually bite you

| Situation | What happens | The fix |
| --- | --- | --- |
| Excel "CSV" with `;` separators (European locale) | everything lands in one column | `csv.reader(f, delimiter=";")` or `pd.read_csv(..., sep=";")` |
| Decimal comma, e.g. `42,50` | parses as 4250 or fails | `pd.read_csv(..., decimal=",")` |
| UTF-8 with a BOM (Excel's "CSV UTF-8") | first column is named `\ufefforder_id` | `encoding="utf-8-sig"` |
| Leading zeros on ids (`007`) | become `7` | read ids as text: `dtype="string"`, keep them strings |
| `.xlsx` file | `open()` gives you binary noise | it is not a CSV. Use `pd.read_excel` (needs `openpyxl`) |
| Huge file + `list(...)` | out of memory | loop over the reader, or use pandas `chunksize` |
| Windows line endings | blank rows in output | `newline=""` on open |
| A file that is not there | `FileNotFoundError` | check `path.exists()` and decide: fail, or skip with a warning |

> [!TIP]
> Before automating anything, open the source file yourself in a text editor and look at the first five lines. Half of all ETL debugging is "the file was not what we assumed".
