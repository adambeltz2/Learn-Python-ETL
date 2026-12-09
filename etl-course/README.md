# etl-course

Companion files for "Python for ETL - a hands-on course for complete beginners".

`course.html` is the entire tutorial in one self-contained page: open it in any
browser, on any device, with no network connection. Bookmarks and the contents
menu work offline.

## Setup

    python3 -m venv .venv              # Windows: python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

## Run, in this order

    python make_data.py                        # writes data/raw/*.csv (20 messy rows)
    python clean_orders.py                     # the pandas cleaning walk-through (Part 3)
    python pipeline.py --run-date 2026-01-06   # the capstone pipeline (Part 5)
    python query.py                            # reads the warehouse back with SQL (Part 5.3)
    python -m pytest -q                        # the tests (Part 6)

`pipeline.py` is safe to re-run: it upserts into `data/warehouse.db`, so running it
twice leaves the same 15 rows. `--max-reject-rate 0.05` makes it fail on purpose.

`query.py` only reads: revenue by country and by month from `data/warehouse.db`, with
`--country UK` to filter. If the totals match what `pipeline.py` printed, the load is
real and not just a log line.

Outputs land in `data/out/`.
