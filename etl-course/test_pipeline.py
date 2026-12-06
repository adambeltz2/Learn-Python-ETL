import sqlite3

import pandas as pd
import pytest

from pipeline import load, transform


def frame(**overrides):
    base = {
        "order_id": ["1"],
        "cust_id": ["C1"],
        "order_date": ["2026-01-01"],
        "amount": ["10.00"],
        "currency": ["GBP"],
    }
    base.update(overrides)
    # broadcast one-value columns so a two-row frame is possible
    n = max(len(v) for v in base.values())
    base = {k: v * n if len(v) == 1 else v for k, v in base.items()}
    return pd.DataFrame(base, dtype="string")


CUSTOMERS = pd.DataFrame({"customer_id": ["C1"], "country": ["UK"]}, dtype="string")


def loadable_rows():
    """Two rows already shaped like transform()'s output."""
    return pd.DataFrame(
        {
            "order_id": ["1", "2"],
            "customer_id": ["C1", "C1"],
            "country": ["UK", "UK"],
            "order_date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "amount": [10.0, 11.0],
        }
    )


def stored_ids(db_path):
    """Read the warehouse the way a colleague would: a plain SELECT."""
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT order_id FROM fact_orders").fetchall()
    finally:
        conn.close()
    return {row[0] for row in rows}


def test_valid_row_is_cleaned():
    clean, rejects = transform(frame(amount=[" 1,200.50 "]), CUSTOMERS)
    assert len(rejects) == 0
    assert clean.iloc[0]["amount"] == 1200.5
    assert clean.iloc[0]["country"] == "UK"


def test_bad_amount_is_rejected():
    clean, rejects = transform(frame(amount=["abc"]), CUSTOMERS)
    assert len(clean) == 0
    assert rejects.iloc[0]["reject_reason"] == "amount_not_numeric"


def test_unparseable_date_is_rejected():
    clean, rejects = transform(frame(order_date=["2026-13-45"]), CUSTOMERS)
    assert len(clean) == 0
    assert rejects.iloc[0]["reject_reason"] == "date_not_parseable"


def test_unknown_customer_is_rejected():
    clean, rejects = transform(frame(cust_id=["C999"]), CUSTOMERS)
    assert len(clean) == 0
    assert rejects.iloc[0]["reject_reason"] == "unknown_customer"


def test_duplicate_keeps_last():
    clean, _ = transform(frame(order_id=["1", "1"], amount=["10.00", "12.00"]), CUSTOMERS)
    assert len(clean) == 1
    assert clean.iloc[0]["amount"] == 12.0


def test_load_verification_passes_when_counts_agree(tmp_path):
    db = tmp_path / "warehouse.db"

    assert load(loadable_rows(), db) == 2
    assert stored_ids(db) == {"1", "2"}

    # it is an upsert, not an insert: the same batch twice is still two rows
    assert load(loadable_rows(), db) == 2
    assert stored_ids(db) == {"1", "2"}


def test_load_verification_fails_when_rows_go_missing(tmp_path, monkeypatch):
    db = tmp_path / "warehouse.db"
    # pretend the warehouse kept only one of the two rows we sent
    monkeypatch.setattr("pipeline.count_stored", lambda conn, keys: len(keys) - 1)

    with pytest.raises(RuntimeError, match="load verification failed: sent 2 rows"):
        load(loadable_rows(), db)

    # the guard fires on a disagreeing count, not on a failed commit: both rows
    # really are in the table, which is exactly what a verified load promises
    assert stored_ids(db) == {"1", "2"}
