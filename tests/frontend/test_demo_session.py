"""The public demo (frontend/app.py) must not change data/sample_expenses.csv.

Each test runs the page with Streamlit's in-process AppTest (no server) from a
temporary folder holding a copy of the CSV, so code that writes the CSV only
ever writes that copy.
"""
import shutil
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "frontend" / "app.py"
REAL_CSV = ROOT / "data" / "sample_expenses.csv"
NEW_AMOUNT = 4321.0


@pytest.fixture
def demo_dir(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    shutil.copy(REAL_CSV, tmp_path / "data" / "sample_expenses.csv")
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(ROOT / "frontend"))
    return tmp_path


def open_visit():
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    return at


def save_first_row(at, amount):
    at.number_input[0].set_value(amount)
    save = next(b for b in at.button if b.label == "Save Expenses")
    save.click().run()


# Each test checks its own claim first, then that the page did not crash.

def test_saving_leaves_the_shared_csv_unchanged(demo_dir):
    csv = demo_dir / "data" / "sample_expenses.csv"
    before = csv.read_bytes()
    real_before = REAL_CSV.read_bytes()
    at = open_visit()

    save_first_row(at, NEW_AMOUNT)

    assert csv.read_bytes() == before, "saving in the demo rewrote data/sample_expenses.csv"
    assert REAL_CSV.read_bytes() == real_before
    assert not at.exception, at.exception


def test_second_visitor_does_not_see_first_visitors_entry(demo_dir):
    save_first_row(open_visit(), NEW_AMOUNT)

    second = open_visit()

    assert second.number_input[0].value != NEW_AMOUNT, (
        "a new visit shows the amount another visitor saved"
    )
    assert not second.exception, second.exception


def test_saved_entry_stays_for_the_rest_of_this_visit(demo_dir):
    at = open_visit()
    save_first_row(at, NEW_AMOUNT)

    at.run()

    # Check the stored data, not the form: Streamlit keeps a widget's value by
    # its key even if saving stored nothing.
    stored = at.session_state["expenses"]
    day = stored[stored["expense_date"] == "2024-08-01"]
    assert NEW_AMOUNT in day["amount"].tolist(), (
        f"saving did not store the new amount for 2024-08-01: {day.to_dict('records')}"
    )
    assert not at.exception, at.exception


def test_mixed_date_formats_in_the_csv_do_not_crash_the_demo(demo_dir):
    csv = demo_dir / "data" / "sample_expenses.csv"
    with csv.open("a") as f:
        f.write("2024-08-01,4321,Food,ISO dated row\n")
        f.write("not-a-date,5,Food,unreadable date\n")

    at = open_visit()

    assert not at.exception, at.exception
    amounts = [n.value for n in at.number_input]
    assert NEW_AMOUNT in amounts, f"the 2024-08-01 row written as ISO is missing: {amounts}"
    assert any("1 row" in str(w.value) for w in at.warning), "no warning about the skipped row"


def test_monthly_totals_keep_years_apart(demo_dir):
    csv = demo_dir / "data" / "sample_expenses.csv"
    with csv.open("a") as f:
        f.write("8/10/2025,99,Food,next year\n")

    at = open_visit()

    months = [str(m) for t in at.table for m in t.value.get("Month Name", [])]
    assert "August 2024" in months and "August 2025" in months, (
        f"August 2024 and August 2025 are not shown separately: {months}"
    )
    assert not at.exception, at.exception


def test_page_says_changes_last_only_for_this_visit(demo_dir):
    at = open_visit()

    texts = [e.value for kind in ("info", "caption", "markdown", "warning") for e in getattr(at, kind)]

    assert any("only for this visit" in str(t) for t in texts), (
        "the page does not tell visitors their changes last only for this visit"
    )
    assert not at.exception, at.exception
