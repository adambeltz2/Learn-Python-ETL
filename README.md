# Python for ETL — a hands-on course

A beginner course that teaches Python by building a real, small ETL pipeline: read
messy CSV files, clean them, load them into SQLite, then query the warehouse back to
prove the load happened.

**Read it here:** open [`index.html`](index.html) — the whole course is one
self-contained page (no network, no fonts, no scripts from anywhere). Bookmarks and the
contents menu work offline. It is also live at
<https://adambeltz2.github.io/Learn-Python-ETL/>.

Want it on a phone? Download [`etl-course.zip`](etl-course.zip), unzip it, and open
`course.html` in the phone's browser.

## What is in here

| Path | What it is |
| --- | --- |
| `index.html` | The course, as one self-contained page. **Generated — do not edit by hand.** |
| `etl-course/` | The companion scripts the course walks through, plus the same `course.html` and a `README.md` with setup steps. |
| `_build/md/` | The course text, one Markdown file per section. **This is the source of truth.** |
| `_build/build.py` | Turns the Markdown into `index.html` and `etl-course/course.html`. |
| `_build/build_all.sh` | Rebuild everything: page and zip. |
| `_build/make_zip.py` | Packs `etl-course/` (and the MIT notice) into `etl-course.zip`; Python rather than the `zip` command, so it runs on Windows. |
| `_build/test_page.py` | Integrity tests: copies identical, code blocks match the shipped scripts, zip matches the page and carries the licence, printed contents covers every section, every exercise links to its sketch. |
| `_build/test_transcripts.py` | Runs the scripts in a scratch folder and checks the page still quotes what they print: the checkpoints, the pytest count, the reject-rate errors. |
| `_build/requirements.txt` | The pinned build dependency (`markdown`). |
| `.github/workflows/` | CI that rebuilds and fails on drift; `pages.yml` can publish from the build. |
| `BACKLOG.md` | Ranked follow-ups, what is already shipped, and what was deliberately rejected. |
| `LICENSE` | MIT. |
| `CHANGELOG.md` | What changed in each version, so a copy saved months ago can be identified. |
| `etl-course.zip` | The `etl-course/` folder as one download. |

## Run the code

    cd etl-course
    python3 -m venv .venv              # Windows: python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

    python make_data.py                        # writes data/raw/*.csv (20 messy rows)
    python clean_orders.py                     # the pandas cleaning walk-through
    python pipeline.py --run-date 2026-01-06   # the capstone pipeline
    python query.py                            # reads the warehouse back with SQL
    python -m pytest -q                        # the tests

`pipeline.py` is safe to re-run — it upserts into `data/warehouse.db`, and checks its own
load with a `SELECT COUNT(*)` after the upsert.

## Editing the course

The Markdown in `_build/md/` is the single source. `index.html`, `etl-course/course.html`
and the site copies are all generated from it, so editing the HTML directly will be
overwritten on the next build.

    pip install markdown          # the only build dependency
    bash ./_build/build_all.sh

That script rebuilds the page and refreshes `etl-course.zip`. Then check that
nothing drifted:

    python -m pytest -q _build/test_page.py _build/test_transcripts.py

CI runs those tests plus the pipeline tests on every push — on Python 3.12 and 3.14,
Ubuntu and Windows — and fails if a committed copy no longer matches a fresh build
from the Markdown. Code examples in the Markdown must stay byte-identical to the shipped
scripts in `etl-course/` — the course says "type what you see", so a drift there is a bug.
The transcript tests cover the other half of that promise: the console output the
page quotes has to be output the scripts still print.

## Live site

<https://adambeltz2.github.io/Learn-Python-ETL/> — the course, served by GitHub Pages
from `main`. The same URL holds `etl-course.zip`, `etl-course/course.html` and the
companion scripts.

`CHANGELOG.md` records what changed in each version, so the stamp in the footer can be
turned into a list of fixes. There is one live copy, built from the Markdown in
`_build/md/`; nothing is published anywhere else.

## Licence

MIT — see [`LICENSE`](LICENSE). Use it, fork it, teach from it.
