"""Checks that the transcripts on the page match what the scripts really print.

The page quotes output in `text` blocks: the three checkpoints, the pytest
summary, and the quality-gate error. `test_page.py` cannot see those — it only
compares the code blocks — so a log line that changes leaves the reader
comparing their screen to a page that is wrong.

Run after a build, from the repo root:

    python -m pytest -q _build/test_page.py _build/test_transcripts.py

Each test reads the outputs of one run of the course, done the way the README
says to do it, in a scratch folder. The tests only compare what does not move:
the timestamps and the seconds in `7 passed in 0.44s` are deliberately ignored,
because they are examples, not claims.
"""

import html
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
COURSE = ROOT / "etl-course"
SCRIPTS = (
    "make_data.py",
    "clean_orders.py",
    "pipeline.py",
    "query.py",
    "test_pipeline.py",
)
RUN_DATE = "2026-01-06"


def page():
    return html.unescape((ROOT / "index.html").read_text(encoding="utf-8"))


def not_quoted(line):
    return f"the page does not quote {line!r} any more"


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    """Run the course end to end once, in a scratch copy of the scripts."""
    folder = tmp_path_factory.mktemp("course")
    for name in SCRIPTS:
        shutil.copy(COURSE / name, folder / name)

    def run(*args):
        return subprocess.run(
            [sys.executable, *args],
            cwd=folder,
            capture_output=True,
            text=True,
            # a Windows console defaults to a legacy code page, which would
            # mangle anything non-ASCII and fail these comparisons for a reason
            # that has nothing to do with the page
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
            timeout=300,
        )

    return {
        "run": run,
        "make_data": run("make_data.py"),
        "pipeline": run("pipeline.py", "--run-date", RUN_DATE),
        "pipeline_again": run("pipeline.py", "--run-date", RUN_DATE),
        "query": run("query.py"),
        "pytest": run("-m", "pytest", "-q"),
    }


def test_the_practice_data_checkpoint_is_true(session):
    result = session["make_data"]
    line = "wrote data/raw/orders.csv (20 rows)"
    assert result.returncode == 0, result.stderr
    assert line in result.stdout, f"make_data.py now prints:\n{result.stdout}"
    assert line in page(), not_quoted(line)


def test_the_pipeline_checkpoint_is_true(session):
    result = session["pipeline"]
    assert result.returncode == 0, result.stderr
    log = result.stderr
    for line in (
        "transformed: 15 clean, 4 rejected (21% rejected)",
        "loaded 15 rows;",
    ):
        assert line in log, f"pipeline.py no longer prints {line!r}:\n{log}"
        assert line in page(), not_quoted(line)

    # a second run must still say fifteen: thirty would mean the upsert broke
    assert "loaded 15 rows;" in session["pipeline_again"].stderr
    assert "loaded 30 rows" not in page()


def test_the_query_checkpoint_is_true(session):
    result = session["query"]
    assert result.returncode == 0, result.stdout
    line = "data/warehouse.db: 15 rows, last loaded "
    assert line in result.stdout, result.stdout
    assert line in page(), not_quoted(line)

    # the page's timestamp is an example; the revenue it prints is the claim
    for row in ("2026-01      14  1962.90", "2026-02       1    87.49"):
        assert row in result.stdout, f"query.py no longer prints {row!r}:\n{result.stdout}"
        assert row in page(), not_quoted(row)


def test_the_quoted_pytest_count_is_true(session):
    result = session["pytest"]
    assert result.returncode == 0, result.stdout + result.stderr
    match = re.search(r"(\d+) passed", result.stdout)
    assert match, f"pytest printed no summary:\n{result.stdout}"
    passed = match.group(1)

    source = (COURSE / "test_pipeline.py").read_text(encoding="utf-8")
    declared = len(re.findall(r"^def test_", source, flags=re.M))
    assert int(passed) == declared, (
        f"{passed} tests ran but test_pipeline.py defines {declared}"
    )
    assert f"{passed} passed" in page(), not_quoted(f"{passed} passed")


def test_every_quoted_reject_rate_error_is_one_the_pipeline_prints(session):
    quotes = set(
        re.findall(
            r"reject rate (\d+)% exceeds the (\d+)% limit - stopping", page()
        )
    )
    assert quotes, "the page no longer quotes the quality-gate error"
    for seen, limit in sorted(quotes):
        expected = f"reject rate {seen}% exceeds the {limit}% limit - stopping"
        result = session["run"](
            "pipeline.py",
            "--run-date",
            RUN_DATE,
            "--max-reject-rate",
            str(int(limit) / 100),
        )
        assert result.returncode == 1, (
            f"the page quotes {expected!r}, but a {seen}% reject rate passes a "
            f"{limit}% limit, so no reader can ever see it"
        )
        assert expected in result.stderr, (
            f"the page quotes {expected!r}; the pipeline printed:\n{result.stderr}"
        )
