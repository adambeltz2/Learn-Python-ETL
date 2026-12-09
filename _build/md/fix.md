# When it breaks

*Start here*, step 7 covers setup: Python not on your PATH, the venv not active, the editor saving `hello.txt`. This page is everything after that — the errors you meet once real data is involved. Find your message, do the fix, run the command again.

> [!TIP]
> Commands here are written for macOS, Linux or Git Bash. In Windows PowerShell the Python command is `python`, not `python3` (*Start here*, step 1), and `head` and `wc` do not exist there — where that matters, the PowerShell line sits under the bash one.

## How to read an error, in ten seconds

A Python traceback looks scary and is mostly a map. Read it bottom-up:

1. **The last line** is the actual error and the only part you need first: `KeyError: 'amount'`.
2. **The line above it** is where it happened, with a file name and line number: `pipeline.py, line 90`.
3. **Everything above that** is the path the program took to get there. It only matters if you are debugging someone else's code.

Then ask one question: *is this my code, my data, or my setup?* Almost everything below is one of those three.

## Files and folders

#### `FileNotFoundError: [Errno 2] No such file or directory: 'data/raw/orders.csv'`

The pipeline is looking for the practice data and it is not there. Either you have not made it yet, or you are running from the wrong folder. Both are fixed the same way:

```bash
pwd                      # should end in etl-course
python3 make_data.py     # writes data/raw/orders.csv (20 rows)
ls data/raw              # customers.csv  orders.csv
```

#### `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xa3 in position 42`

The file was saved by Excel on Windows, which often uses an older encoding. Try, in order: re-save the file as **CSV UTF-8** from Excel, then `pd.read_csv(path, encoding="utf-8-sig")`, then `encoding="latin-1"` as a last resort. If the fix that works is `latin-1`, write a comment saying why — that is a decision someone will ask you about.

#### The first column is called `\ufefforder_id` and nothing matches

That is a byte-order mark: the same Excel problem, wearing a hat. Read with `encoding="utf-8-sig"` and the column name comes back clean.

## pandas

#### `KeyError: 'amount'`

The column is not called what you think. Print what is actually there before guessing:

```python
print(df.columns.tolist())
```

Common culprits: a leading space (`" amount"`), capital letters, a renamed export, or the `\ufeff` mark above. Fix with `df.rename(columns={...})` once, at the top, instead of hunting for it later.

#### `TypeError: unsupported operand type(s) for +: 'float' and 'str'`

One of the values is still text — a `"1,200.00"`, a `" 42.50 "`, or an empty string. Numbers arriving as text is normal; CSV has no types. Convert explicitly and let bad values become `NaN` instead of crashing:

```python
df["amount"] = pd.to_numeric(
    df["amount"].str.replace(",", "", regex=False).str.strip(),
    errors="coerce",
)
```

#### Every amount became `NaN` after converting

`to_numeric` did its job: none of those strings were numbers. Look at three raw values first — `df["amount"].head(3).tolist()` — and you will usually see a currency symbol, a thousands separator or a decimal comma (`1.200,50`).

#### `MergeError: Merge keys are not unique in right dataset`

You asked for `validate="many_to_one"` and the right-hand table has duplicate keys. Either the lookup is not unique (deduplicate it: `drop_duplicates(subset=["customer_id"], keep="last")`), or your assumption about the data was wrong. Do not delete the `validate=` argument to make the error go away; it is telling you a join would have duplicated rows.

#### `ParserError: Error tokenizing data. C error: Expected 5 fields in line 12, saw 7`

A stray comma or an unclosed quote in the CSV — usually one unquoted value containing a comma. Open the file at that line. If you genuinely cannot fix the source, `pd.read_csv(path, on_bad_lines="skip")` will skip the row, but log how many you skipped or you will silently lose data.

#### `ChainedAssignmentError: A value is being set on a copy of a DataFrame or Series`

You assigned in two steps — `df[mask]["amount"] = 0`, or `df["amount"][mask] = 0`. In pandas 3 that never updates `df`: the first step hands back a copy, the second step writes into the copy, and the copy is thrown away. No exception, no red text — just the old numbers still sitting there.

If you searched for `SettingWithCopyWarning`: that warning was removed in pandas 3.0, and this is what replaced it. Advice to "add `.copy()` to silence it" is about pandas 2 and will not fix anything here.

Assign in one step, naming the rows and the column together:

```python
df.loc[mask, "amount"] = 0      # changes df
df[mask]["amount"] = 0          # changes a temporary copy, then discards it
```

pandas may print the `ChainedAssignmentError` warning when it notices, but it is a warning despite the name and it is easy to miss above your own log lines. Treat "I ran the fix and nothing changed" as this bug until you have proved otherwise.

`.copy()` still has a job — keeping a filtered frame you intend to keep editing (`uk = df[df["country"] == "UK"].copy()`). It is not a fix for an assignment.

## The database

#### `sqlite3.OperationalError: no such table: fact_orders`

The table does not exist yet, so the load never ran against this file — often because `--db` points somewhere else. Check which file you are opening and whether it has any tables:

```bash
python3 -c "import sqlite3;print(sqlite3.connect('data/warehouse.db').execute('select name from sqlite_master').fetchall())"
```

#### `sqlite3.OperationalError: database is locked`

Another program is holding the file: DB Browser for SQLite, an open Excel sheet, or a second terminal running a long query. Close it and re-run. If nothing is obviously open, the database lives at `data/warehouse.db` — check nothing else has it.

#### `PermissionError: [Errno 13] Permission denied: 'data/warehouse.db'`

Windows, almost always: the file is open in another program, or it sits in a folder your user cannot write to. Move the project out of `Program Files` / `OneDrive` and into `~/etl-course`.

#### `no database at data/warehouse.db`

That is `query.py` speaking, not a crash. It means exactly what it says: run the load first.

```bash
python3 pipeline.py --run-date 2026-01-06
python3 query.py
```

## The pipeline

#### `reject rate 21% exceeds the 5% limit - stopping`

You only see this after tightening the gate with `--max-reject-rate`; the default is 25%, and 21% of rows rejected gets through it. The guard did its job. Look at what it rejected before changing the limit:

```bash
head -5 data/out/rejects_2026-01-06.csv                  # macOS, Linux, Git Bash
Get-Content data/out/rejects_2026-01-06.csv -TotalCount 5 # Windows PowerShell
```

The `reject_reason` column names the rule that fired (`amount_not_numeric`, `date_not_parseable`, `unknown_customer`, …). Fix the data or fix the rule. Raising `--max-reject-rate` to get past this is how a pipeline silently loads rubbish — and it is the exact mistake this course is trying to teach you not to make.

#### `load verification failed: sent 15 rows, found 0 of them in data/warehouse.db`

The rows went somewhere else — a different `--db` path, usually. The check compares what it sent against what the same connection can read back, so a `0` here almost always means two different database files are in play.

#### `no input rows at all - is the export broken?`

The file exists but parsed to zero rows: an empty file, a header-only file, or a `--input` folder with the wrong name. `wc -l data/raw/orders.csv` should say 21 lines, header plus 20 — in PowerShell that is `(Get-Content data/raw/orders.csv).Count`.

#### `ModuleNotFoundError: No module named 'pyarrow'`

`to_parquet` needs pyarrow, which ships with pandas only sometimes:

```bash
python3 -m pip install pyarrow
```

Then check it is the venv's Python doing the work: your prompt should start with `(.venv)`.

#### The script exits with status 1 and no message you recognise

Exit code 1 is deliberate: the pipeline returns 1 for "the data was too bad to load". The reason is in the log line above it. In a scheduler, that non-zero exit is the whole point — it is how the job says *do not trust this run*.

## Tests

#### `python -m pytest -q` finds nothing, or every test errors

Run it from inside `etl-course/`, not from your home folder, and make sure pytest is installed in the active venv (`python -m pip install pytest`). Running `python test_pipeline.py` directly is not the same thing — that just executes the file, and pytest's fixtures will not exist.

#### `fixture 'tmp_path' not found`

Same cause: pytest is not the thing running the file. Use `python -m pytest -q`.

## Nothing above matches

**Compare your file with the shipped one first.** When the output is wrong but nothing crashed, the usual cause is a line typed slightly differently, and the shipped script is the reference answer. It is inside `etl-course.zip`, linked beside this page. Put your file next to the unzipped folder and compare them:

```bash
diff -u my_pipeline.py etl-course/pipeline.py     # macOS, Linux, Git Bash
fc my_pipeline.py etl-course\pipeline.py          # Windows PowerShell or cmd
```

No output (or `FC: no differences encountered`) means the two files are identical, so the problem is in your data or your environment, not your typing. One changed line is usually the answer. In VS Code you can skip the terminal: right-click the reference file → **Select for Compare**, right-click yours → **Compare with Selected**.

If the files really are the same:

- Copy the **last line** of the error, not the whole wall of text, and search for that.
- Comment out half the program and see whether the error survives. Halving repeatedly finds the line in about six tries, however long the file is.
- Reduce the input: does it fail on two rows as well as two thousand? Almost every data bug reproduces on a small file.
- Still stuck? Use the "Open an issue" link in the footer with the section, the command you typed, and the exact message. That is a bug report someone can act on — and it is the same shape of report you will be writing about your own pipelines soon.
