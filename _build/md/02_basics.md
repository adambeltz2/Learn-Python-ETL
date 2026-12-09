# Part 1 · Python basics, through an ETL lens

Every concept here gets introduced because you will use it to move data. If a feature of Python is not useful for that, this part leaves it out.

Work in a file called `part1.py` in your project folder. Add to it as you go, and re-run it after each section with `python part1.py`. That spelling works on Windows too, as long as the venv from *Start here* step 4 is active — and it should be, for every command in this course.

## 1.1 A program is a list of instructions

Python runs your file top to bottom, one line at a time, and ignores blank lines. `print()` shows something on screen. That is the entire mental model you need to start.

```python
print("starting")
print("done")
```

```text
starting
done
```

## 1.2 Values and types

Everything in Python is a **value** with a **type**. There are six you will meet daily:

| Type | Example | Use in ETL |
| --- | --- | --- |
| `int` | `1001` | ids, counts, quantities |
| `float` | `25.0`, `0.1` | money-ish numbers, rates |
| `str` | `"GBP"`, `"Ada"` | everything that comes out of a CSV |
| `bool` | `True`, `False` | flags: is_paid, is_deleted |
| `None` | `None` | **missing** — this is the big one |
| `list`, `dict` | `[1, 2]`, `{"a": 1}` | many values, one record |

```python
print(type(1001))       # <class 'int'>
print(type(25.0))       # <class 'float'>
print(type("1001"))     # <class 'str'>
print(type(None))       # <class 'NoneType'>
```

Two traps worth internalising now:

```python
print(1001 + 1)         # 1001 + 1 = 1002
print("1001" + "1")     # '10011'  <- strings stick together, they do not add
print(float("1001") + 1)  # 1002.0  <- convert first
```

A `"1001"` from a CSV is **text that looks like a number**. Numbers you read from a file are strings until you convert them. Most beginner ETL bugs are exactly this.

`None` means "no value". Missing cells, absent optional fields, failed lookups — all `None`. You will spend a lot of your career deciding what to do when something is `None`.

> [!WARNING]
> `float` is not exact. `0.1 + 0.2` is `0.30000000000000004`. For money, either round at the boundary (2 decimals) or store integer pence/cents. Do not compare floats with `==`; compare `abs(a - b) < 0.01`.

## 1.3 Variables

A variable is a name pointing at a value. `=` means "put this value in this name", not "is equal to".

```python
order_id = 1001
amount = 25.0
currency = "GBP"
is_paid = True
```

Names are lowercase with underscores (`order_total`, not `orderTotal`), and they should say what the thing is. You will read your own code far more often than you write it.

```python
order_total = 25.0
order_total = order_total + 5.0     # the same thing, shorter:
order_total += 5.0
print(order_total)                  # 30.0
```

## 1.4 f-strings: how you will build every message

Put an `f` before the quotes, then put variables inside `{}`. This is how you will write logs, filenames and error messages for the rest of your life.

```python
order_id = 1001
amount = 25.0
currency = "GBP"

print(f"Order {order_id}: {amount:.2f} {currency}")   # Order 1001: 25.00 GBP
print(f"{amount:.2f}")      # 25.00   - 2 decimal places
print(f"{1234.5678:,.2f}")  # 1,234.57 - with thousands separator
print(f"{len('abc')}")      # 3       - any expression works
print(f"{amount > 10}")     # True
```

## 1.5 Strings: your text-cleaning toolkit

Almost every cleaning job starts with strings. These are the methods you will actually use:

```python
raw = "  ACME Ltd.  "

print(repr(raw.strip()))            # 'ACME Ltd.'      remove surrounding spaces
print(raw.strip().lower())          # 'acme ltd.'
print(raw.strip().upper())          # 'ACME LTD.'
print("1,200.50".replace(",", ""))  # '1200.50'
print("2026-01-05".split("-"))      # ['2026', '01', '05']
print("GB".startswith("G"))         # True
print("Paid" in "Paid in full")     # True
print(len("GBP"))                   # 3
```

Cleaning text is usually chaining these:

```python
country = "  united kingdom "
country = country.strip().upper().replace("UNITED KINGDOM", "UK")
print(country)                      # 'UK'
```

> [!TIP]
> `repr()` shows you the quotes and the invisible characters, so `' ACME Ltd. '` is obvious where `print()` would hide the spaces. When a comparison mysteriously fails, print `repr()` of both sides.

## 1.6 Lists: an ordered pile of things

A list holds many values in order. Square brackets, comma separated.

```python
currencies = ["GBP", "USD", "EUR"]

print(currencies[0])        # GBP   - counting starts at ZERO
print(currencies[-1])       # EUR   - -1 is the last one
print(len(currencies))      # 3
print(currencies[0:2])      # ['GBP', 'USD']

currencies.append("JPY")             # add to the end
print("JPY" in currencies)           # True
print(sorted(currencies))            # ['EUR', 'GBP', 'JPY', 'USD']
print(sum([1, 2, 3]))                # 6
print(max([1, 2, 3]), min([1, 2, 3]))  # 3 1
```

Two facts that trip up every beginner: indexes start at **0**, and `len()` counts items so the last valid index is `len(...) - 1`.

## 1.7 Dictionaries: one record, with named fields

A dict maps **keys** to **values**. This is the shape a single row of data takes.

```python
order = {
    "order_id": 1001,
    "customer": "Ada",
    "amount": 25.0,
}

print(order["customer"])        # Ada
print(order.get("country"))     # None  - missing keys are safe with .get()
print(order.get("country", "UNKNOWN"))   # UNKNOWN - with a default

order["country"] = "UK"         # add or replace a key
print(order)                    # {'order_id': 1001, ..., 'country': 'UK'}
print(list(order.keys()))       # ['order_id', 'customer', 'amount', 'country']
```

`order["country"]` on a missing key raises `KeyError` and stops your program. `order.get("country")` returns `None` instead. In ETL, `.get()` with a default is often what you want for optional columns.

## 1.8 A list of dictionaries is a table

This is the single most important idea in the course. A table is a **list of dicts**, one dict per row, and the keys are the column names.

```python
orders = [
    {"order_id": 1001, "customer": "Ada", "amount": 25.0},
    {"order_id": 1002, "customer": "Grace", "amount": 130.5},
    {"order_id": 1003, "customer": "Ada", "amount": 1200.0},
]
```

| order_id | customer | amount |
| --- | --- | --- |
| 1001 | Ada | 25.0 |
| 1002 | Grace | 130.5 |
| 1003 | Ada | 1200.0 |

Every CSV reader, every API response, and pandas itself can be understood as this shape. If you can reason about a list of dicts, you can reason about data.

## 1.9 if, elif, else

Comparisons produce `True` or `False`. Combine them with `and`, `or`, `not`.

```python
amount = 130.5

if amount > 100:
    print("large")
elif amount > 10:
    print("medium")
else:
    print("small")
```

The **indentation** (4 spaces) is not decoration — it is how Python knows which lines belong inside the `if`. Every line at the same depth belongs together. This is why Python has no curly braces, and why mixing tabs and spaces breaks things.

Useful conditions:

```python
print(amount > 0 and amount < 1000)    # True
print(amount == 0 or amount is None)   # False
print(not amount)                      # False
```

> [!WARNING]
> Use `is None`, never `== None`. And beware `if amount:` — it is `False` for `0`, `0.0`, `""` and `None`. A real amount of zero would be silently treated as missing. Write `if amount is not None:` when zero is a legitimate value.

## 1.10 Loops

`for` runs a block once per item.

```python
total = 0.0
for order in orders:
    print(f"processing {order['order_id']}")
    total = total + order["amount"]

print(f"Total: {total:.2f}")     # Total: 1355.50
```

Note `order['order_id']` uses single quotes inside the f-string's double quotes — the outer quotes decide where the string ends, so you have to alternate.

When you need the position as well:

```python
for i, order in enumerate(orders, start=1):
    print(i, order["order_id"])
```

Nested loops, for example joining two lists by hand — works, but you will replace this with pandas later for a reason:

```python
customers = [{"customer_id": 1, "name": "Ada"}, {"customer_id": 2, "name": "Grace"}]

for order in orders[:1]:
    for customer in customers:
        if customer["customer_id"] == order.get("customer_id"):
            print(order["order_id"], customer["name"])
```

## 1.11 Functions: named, reusable steps

A function takes inputs (**parameters**), does something, and optionally returns a value. Every transform step in a real pipeline is a function, because functions can be tested, reused and reasoned about.

```python
def to_pence(amount_gbp):
    """Convert a pound amount to whole pence, rounded."""
    return round(amount_gbp * 100)


print(to_pence(25.0))       # 2500
print(to_pence(19.99))      # 1999
```

- `def` starts the definition; the body is indented.
- `return` hands a value back. A function without `return` gives you `None`.
- The docstring (the `"""..."""` line) explains what it does. Write one for anything you will not remember next week.
- Parameters can have defaults: `def to_pence(amount_gbp, rate=1.0):`

A function can return a dict — that is how one transform step hands its result to the next:

```python
def summarise(rows):
    return {
        "order_count": len(rows),
        "revenue": round(sum(r["amount"] for r in rows), 2),
    }


print(summarise(orders))    # {'order_count': 3, 'revenue': 1355.5}
```

> [!WARNING]
> Never use a list or dict as a default argument (`def f(rows=[])`). It is created once and shared by every call, so items pile up. Use `def f(rows=None)` and set `rows = [] if rows is None else rows` inside.

## 1.12 Comprehensions: building a list in one line

A comprehension is a loop plus an `append`, compressed. You will read these constantly in other people's code, so you must be able to parse them even if you prefer writing loops.

```python
# the long way
big_orders = []
for order in orders:
    if order["amount"] > 50:
        big_orders.append(order)

# the comprehension way
big_orders = [o for o in orders if o["amount"] > 50]
```

Read it as: *"give me `o`, for each `o` in `orders`, where `o["amount"] > 50`"*. Order matters: the loop comes first, the filter comes last.

Transform instead of filter by putting an expression at the front:

```python
amounts = [o["amount"] for o in orders]              # [25.0, 130.5, 1200.0]
names_upper = [o["customer"].upper() for o in orders]  # ['ADA', 'GRACE', 'ADA']
```

There is also a dict comprehension, which is perfect for building a lookup table:

```python
by_id = {o["order_id"]: o for o in orders}
print(by_id[1002]["customer"])     # Grace
```

## 1.13 Tallying, sorting, deduplicating

Three jobs you will do weekly, with no library at all.

**Tally by a key** — the `.get(key, 0) + value` idiom:

```python
revenue_by_customer = {}
for order in orders:
    name = order["customer"]
    revenue_by_customer[name] = revenue_by_customer.get(name, 0) + order["amount"]

print(revenue_by_customer)    # {'Ada': 1225.0, 'Grace': 130.5}
```

**Sort** — `sorted()` returns a new list, `key=` says what to sort by:

```python
by_amount = sorted(orders, key=lambda o: o["amount"], reverse=True)
print([o["order_id"] for o in by_amount])     # [1003, 1002, 1001]
```

`lambda` is just a nameless one-line function: `lambda o: o["amount"]` means "given `o`, use `o["amount"]`".

**Deduplicate** — a `set` holds unique values, which makes it the cheapest deduplicator:

```python
ids = ["1001", "1002", "1001"]
print(set(ids))                 # {'1001', '1002'}
print(list(dict.fromkeys(ids))) # ['1001', '1002'] - unique AND keeps order
```

## 1.14 Putting it together: your first pure-Python cleaning step

No libraries. Read the shape of it: a helper that returns `None` on bad input, a loop that sorts rows into `clean` and `rejects`.

```python
rows = [
    {"order_id": "1001", "amount": "25.00"},
    {"order_id": "1002", "amount": "1,200.50"},
    {"order_id": "1003", "amount": ""},
]


def parse_amount(text):
    """Turn '1,200.50' into 1200.5. Return None if it is not a number."""
    try:
        return float(text.replace(",", "").strip())
    except ValueError:
        return None


clean = []
rejects = []

for row in rows:
    amount = parse_amount(row["amount"])
    if amount is None:
        rejects.append(row)
    else:
        clean.append({**row, "amount": amount})

print(clean)
print(rejects)
```

```text
[{'order_id': '1001', 'amount': 25.0}, {'order_id': '1002', 'amount': 1200.5}]
[{'order_id': '1003', 'amount': ''}]
```

`{**row, "amount": amount}` copies the row and replaces one field — a preview of how every transform you write will work. `try`/`except` is covered properly in Part 2.

## 1.15 Libraries: the code you did not write

Everything so far used names Python hands you for free: `print`, `len`, `sorted`, `dict`. A **library** is a folder of Python files someone else wrote, which you borrow from instead of writing that code yourself. There are two kinds, and the difference is the first thing to check when something breaks.

| Kind | Where it comes from | Do you install it? |
| --- | --- | --- |
| **Standard library** | Ships with Python itself | No. It is already on your machine |
| **Third-party** | Downloaded from the internet | Yes, with `pip install` |

Part 0, step 5 ran `pip install pandas pyarrow`. That downloaded two third-party libraries into your project's `.venv` and did nothing else. `sqlite3` — the database the entire course loads into — ships with Python, so you never install it. That single distinction explains most of the confusion around "which library do I need?".

Here is the whole cast, so no import line later in the course is a surprise. The last three you meet in Part 6; ignore them until then.

| Library | What it is for | Comes with Python? | You meet it in |
| --- | --- | --- | --- |
| `csv` | read and write CSV files without pandas | yes | Part 2 |
| `json` | read and write JSON | yes | Part 2 |
| `pathlib` | file paths as objects | yes | Part 2 |
| `datetime` | dates and times | yes | Part 2 |
| `logging` | log lines instead of `print` | yes | Part 2 |
| `sqlite3` | a real SQL database in one file | yes | Part 4 |
| `argparse` | command-line flags like `--run-date` | yes | Part 5 |
| `pandas` | tables: read, clean, join, aggregate | no | Part 3 |
| `pyarrow` | the Parquet file format | no | Part 3 |
| `numpy` | fast number arrays; pandas depends on it | no — arrives with pandas | Part 3 |
| `pytest` | running tests | no | Part 6 |
| `requests` | calling HTTP APIs | no | Part 6 |
| `boto3` | talking to AWS S3 | no | Part 6 |

### The four ways you will see `import`

An `import` line makes a library's names usable inside the file you are writing. There are four shapes, and the shape tells you what to type afterwards.

**1. `import csv`** — brings the library in under its own name, and you put `csv.` in front of everything from it:

```python
import csv

print(csv.__name__)
print(csv.DictReader)
```

```text
csv
<class 'csv.DictReader'>
```

**2. `from pathlib import Path`** — takes one name *out* of the library, so you can use it bare:

```python
from pathlib import Path
from datetime import UTC, datetime

print(Path("data/raw/orders.csv").name)
print(datetime(2026, 1, 5, tzinfo=UTC).isoformat())
```

```text
orders.csv
2026-01-05T00:00:00+00:00
```

Read it as a shopping list: *"out of `pathlib`, give me `Path` only."* If you had written `import datetime` instead, you would have to type `datetime.datetime(...)` — that doubled word is exactly why the `from` form is so common.

**3. `import pandas as pd`** — the `as` gives the library a **nickname**. That is all it does:

```python
import pandas as pd

print(pd.__name__)
```

```text
pandas
```

`pd` is a habit, not a rule. `import pandas as banana` would work identically, and every pandas tutorial on earth would then be useless to you — which is the real reason to keep the standard nickname. Two are universal enough to memorise safely: `pd` for pandas, `np` for numpy.

**4. `from pipeline import load`** — your own files are libraries too.

When Part 6 writes `from pipeline import load, transform`, it is doing exactly what `from pathlib import Path` does, except `pipeline.py` is a file *you* wrote, sitting in the same folder. No install, no internet — Python looks in the current folder first. This is how one 30-line script grows into a project.

So, at a glance:

| You wrote | You then type |
| --- | --- |
| `import csv` | `csv.DictReader`, `csv.writer` |
| `from pathlib import Path` | `Path("data/raw")` |
| `from datetime import UTC, datetime` | `datetime.now(UTC)` |
| `import pandas as pd` | `pd.read_csv(...)` |
| `import numpy as np` | `np.where(...)` |
| `from pipeline import load` | `load(...)` |

### Where a library actually lives

Run this and read the last word:

```bash
python -c "import pandas; from pathlib import Path; print(Path(pandas.__file__).parent.parent.name)"
```

```text
site-packages
```

That folder is inside `.venv`. It is the reason Part 0 made you create a virtual environment: each project gets its own private `site-packages`, so the pandas this project installed cannot break the pandas another project needs. `pip list` shows everything installed in whichever environment is active right now.

It is also why you will meet one error far more often than any other:

> [!WARNING]
> `ModuleNotFoundError: No module named 'pandas'` has exactly two causes: it is not installed, or it is installed somewhere this terminal cannot see — nearly always because the virtual environment is not active. Check that your prompt starts with `(.venv)` **before** you reinstall anything. Installing while the venv is off puts a second copy in your system Python and fixes nothing.

### You are not supposed to memorise a library

Nobody knows pandas from memory, including people who use it daily. You need three things about any library: its **name**, the two or three functions you actually call, and **how to look up the rest**.

```python
import pandas as pd

help(pd.read_csv)     # the full manual, in your terminal, for that one function
print(len(dir(pd)))   # how many names the library offers (hundreds; you need ten)
```

`help(...)` is the same documentation you would find on the project's website, without leaving the terminal. Press `q` to get out of it. Between that, the official docs, and a search engine that understands the error message, you can use any library you will ever meet.

> [!TIP]
> The import lines at the top of a file are its shopping list, and reading them tells you what the file does before you read a single line of logic. `csv` and `pathlib` only: plain Python. `requests`: it calls an API. `boto3`: AWS. `sqlalchemy`: a database. `pandas`: tables. Six lines, and you know what kind of program you are looking at.

## Exercises

Do these in `part1.py`. Solutions are sketches, not the only right answer — each
exercise links to its own in the Reference.

1. **Filter.** From `orders`, print the ids of orders over 100. [Sketch](#answer-1-1)
2. **Format.** Print each order as `1001 | Ada | £25.00` using an f-string with `.2f`. [Sketch](#answer-1-2)
3. **Tally.** Build a dict of order count per customer (not revenue — count). [Sketch](#answer-1-3)
4. **Function.** Write `def pence_to_pounds(pence)` returning a float with 2 decimals. [Sketch](#answer-1-4)
5. **Comprehension.** Make a list of `"LARGE"` / `"small"` labels, one per order, using a comprehension with a conditional expression: `["LARGE" if o["amount"] > 100 else "small" for o in orders]`. [Sketch](#answer-1-5)
6. **Dedupe and sort.** Given `["b", "a", "b", "c"]`, produce `["a", "b", "c"]` two ways. [Sketch](#answer-1-6)
7. **Stretch.** Rewrite exercise 3 as a dict comprehension using `sum(1 for ...)`. [Sketch](#answer-1-7)

## Errors you will hit in week one

| Error | What it actually means |
| --- | --- |
| `IndentationError` | Your spaces do not line up. Use 4 spaces per level, never tabs |
| `NameError: name 'x' is not defined` | Typo, or you used it before defining it |
| `TypeError: can only concatenate str (not "int") to str` | You added text to a number. Convert first: `str(n)` or `int(text)` |
| `KeyError: 'amount'` | That key is not in the dict — check the spelling or use `.get()` |
| `IndexError: list index out of range` | You asked for item 5 of a 3-item list. Remember indexes start at 0 |
| `ValueError: invalid literal for int()` | `int("12.5")` or `int("")` — convert to `float` first, or handle the empty case |
| `ModuleNotFoundError: No module named 'pandas'` | The library is unavailable to this Python: virtual environment off, or not installed. See 1.15 |

When you meet one of these: read the last line of the traceback, find that line number in your file, and ask "what did I assume that is not true?" That is the whole skill.
