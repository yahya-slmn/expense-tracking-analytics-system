"""The public demo (frontend/app.py) must not change data/sample_expenses.csv.

Each test runs the page with Streamlit's in-process AppTest (no server) from a
temporary folder holding a copy of the CSV, so code that writes the CSV only
ever writes that copy.
"""
import json
import shutil
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "frontend" / "app.py"
API_DIR = ROOT / "frontend" / "api_version"
REAL_CSV = ROOT / "data" / "sample_expenses.csv"
NEW_AMOUNT = 4321.0
SESSION_NOTICE = (
    "This is a demo: your changes last only for this visit and no one else sees them. "
    "Reloading the page starts again from the sample data."
)
HOSTING_NOTICE = (
    "This app keeps what you type only for this visit; the page runs on a hosting service. "
    "Please don't enter real personal details."
)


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


def chart_sort(at, x_field):
    """The x-axis sort setting of the bar chart whose x axis is x_field."""
    seen = []
    for chart in at.get("vega_lite_chart"):
        x = json.loads(chart.proto.spec).get("encoding", {}).get("x", {})
        if x.get("field") == x_field:
            return x.get("sort", "<not set: Altair sorts the labels alphabetically>")
        seen.append(x)
    raise AssertionError(f"no bar chart with a {x_field!r} x axis on the page; x encodings: {seen}")


def months_chart_sort(at):
    return chart_sort(at, "Month Name")


def crashes(at):
    """The messages of the exceptions the page showed, without the stack traces."""
    return [e.message for e in at.exception]


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()


def test_monthly_chart_keeps_months_in_date_order(demo_dir):
    csv = demo_dir / "data" / "sample_expenses.csv"
    with csv.open("a") as f:
        f.write("12/5/2026,7,Food,later month\n")

    at = open_visit()

    # The data is grouped in date order; the chart must not re-sort the labels
    # ("August 2024, December 2026, September 2024").
    sort = months_chart_sort(at)
    assert sort is None, f"the months chart sorts its labels instead of keeping date order: sort={sort!r}"
    assert not at.exception, at.exception


@pytest.fixture
def api_pages(monkeypatch):
    """Make frontend/api_version importable for one test; pytest removes it from sys.path afterwards."""
    monkeypatch.syspath_prepend(str(API_DIR))


API_MONTHS_PAGE = """
from analytics_by_months_api import analytics_months_tab
analytics_months_tab()
"""


def test_api_monthly_chart_keeps_months_in_date_order(api_pages, monkeypatch):
    rows = [
        {"year": 2024, "month": 8, "total_expense": 10.0},
        {"year": 2024, "month": 9, "total_expense": 20.0},
        {"year": 2026, "month": 12, "total_expense": 30.0},
    ]
    response = MagicMock(status_code=200)
    response.json.return_value = rows
    monkeypatch.setattr("requests.get", MagicMock(return_value=response))

    at = AppTest.from_string(API_MONTHS_PAGE, default_timeout=60)
    at.run()

    sort = months_chart_sort(at)
    assert sort is None, f"the API months chart sorts its labels instead of keeping date order: sort={sort!r}"
    assert not at.exception, at.exception


def failed_status():
    response = MagicMock(status_code=500)
    response.json.side_effect = ValueError("no JSON body")
    return MagicMock(return_value=response)


def ok(body):
    response = MagicMock(status_code=200)
    response.json.return_value = body
    return MagicMock(return_value=response)


# Each makes a fake requests.get/post that fails in one way.
BACKEND_FAILURES = [
    pytest.param(failed_status, id="error-status"),
    pytest.param(lambda: MagicMock(side_effect=requests.ConnectionError("backend down")), id="connection-error"),
    pytest.param(lambda: MagicMock(side_effect=requests.Timeout("backend too slow")), id="timeout"),
]


@pytest.mark.parametrize("failing_get", BACKEND_FAILURES)
def test_api_months_page_shows_an_error_when_the_backend_call_fails(api_pages, monkeypatch, failing_get):
    monkeypatch.setattr("requests.get", failing_get())

    at = AppTest.from_string(API_MONTHS_PAGE, default_timeout=60)
    at.run()

    assert not at.exception, f"the page crashed when the backend call failed: {at.exception}"
    assert at.error, "the page shows no error message when the backend call fails"


API_ADD_UPDATE_PAGE = """
from add_update_api import add_update_tab
add_update_tab()
"""


def test_every_backend_call_has_a_timeout(api_pages, monkeypatch):
    calls = []

    def fake(method, body):
        def call(url, *args, **kwargs):
            calls.append((method, url, kwargs))
            response = MagicMock(status_code=200)
            response.json.return_value = body(url)
            return response
        return call

    def get_body(url):
        return [] if "/expenses/" in url else [{"year": 2024, "month": 8, "total_expense": 10.0}]

    def post_body(url):
        return {"Food": {"total": 10.0, "percentage": 100.0}} if "/analytics" in url else {}

    monkeypatch.setattr("requests.get", fake("GET", get_body))
    monkeypatch.setattr("requests.post", fake("POST", post_body))

    add_update = AppTest.from_string(API_ADD_UPDATE_PAGE, default_timeout=60)
    add_update.run()
    click(add_update, "Submit")
    category = AppTest.from_string(API_CATEGORY_PAGE, default_timeout=60)
    category.run()
    click(category, "Get Analytics")
    months = AppTest.from_string(API_MONTHS_PAGE, default_timeout=60)
    months.run()

    for at in (add_update, category, months):
        assert not at.exception, at.exception
    made = {(method, url.split("/")[3]) for method, url, _ in calls}
    assert made == {("GET", "expenses"), ("POST", "expenses"), ("POST", "analytics"), ("GET", "analytics_by_months")}, (
        f"the test did not reach every backend call: {sorted(made)}"
    )
    without = [(method, url) for method, url, kwargs in calls if not (kwargs.get("timeout") or 0) > 0]
    assert not without, f"backend calls without a timeout: {without}"


def test_category_chart_keeps_the_percentage_order(demo_dir):
    at = open_visit()

    click(at, "Get Analytics")

    # The code sorts categories by percentage; the chart must keep that order.
    sort = chart_sort(at, "category")
    assert sort is None, f"the category chart re-sorts its bars instead of keeping percentage order: sort={sort!r}"
    assert not at.exception, at.exception


API_CATEGORY_PAGE = """
from analytics_by_category_api import analytics_category_tab
analytics_category_tab()
"""


def test_api_category_chart_keeps_the_percentage_order(api_pages, monkeypatch):
    response = MagicMock(status_code=200)
    response.json.return_value = {
        "Food": {"total": 30.0, "percentage": 30.0},
        "Rent": {"total": 60.0, "percentage": 60.0},
        "Transport": {"total": 10.0, "percentage": 10.0},
    }
    monkeypatch.setattr("requests.post", MagicMock(return_value=response))
    at = AppTest.from_string(API_CATEGORY_PAGE, default_timeout=60)
    at.run()

    click(at, "Get Analytics")

    sort = chart_sort(at, "Category")
    assert sort is None, f"the API category chart re-sorts its bars instead of keeping percentage order: sort={sort!r}"
    assert not at.exception, at.exception


@pytest.mark.parametrize("failing_get", BACKEND_FAILURES)
def test_api_add_update_page_shows_an_error_when_loading_the_day_fails(api_pages, monkeypatch, failing_get):
    monkeypatch.setattr("requests.get", failing_get())
    save = MagicMock()
    monkeypatch.setattr("requests.post", save)

    at = AppTest.from_string(API_ADD_UPDATE_PAGE, default_timeout=60)
    at.run()

    assert not at.exception, f"the page crashed when loading the day failed: {crashes(at)}"
    assert at.error, "the page shows no error message when loading the day fails"
    # Without the day's expenses, saving the form would replace them with
    # whatever is typed, so the form must not be offered.
    assert not any(b.label == "Submit" for b in at.button), "the save form is shown although the day did not load"
    save.assert_not_called()


@pytest.mark.parametrize("failing_post", BACKEND_FAILURES)
def test_api_add_update_page_shows_an_error_when_saving_fails(api_pages, monkeypatch, failing_post):
    monkeypatch.setattr("requests.get", ok([]))
    monkeypatch.setattr("requests.post", failing_post())
    at = AppTest.from_string(API_ADD_UPDATE_PAGE, default_timeout=60)
    at.run()

    click(at, "Submit")

    assert not at.exception, f"the page crashed when saving failed: {crashes(at)}"
    assert at.error, "the page shows no error message when saving fails"
    assert not at.success, "the page reports success although saving failed"


@pytest.mark.parametrize("failing_post", BACKEND_FAILURES)
def test_api_category_page_shows_an_error_when_the_backend_call_fails(api_pages, monkeypatch, failing_post):
    monkeypatch.setattr("requests.post", failing_post())
    at = AppTest.from_string(API_CATEGORY_PAGE, default_timeout=60)
    at.run()

    click(at, "Get Analytics")

    assert not at.exception, f"the page crashed when the backend call failed: {crashes(at)}"
    assert at.error, "the page shows no error message when the backend call fails"
    assert not at.get("vega_lite_chart"), "the page draws a chart although the backend call failed"


def test_api_category_page_posts_to_the_backend_route(api_pages, monkeypatch):
    post = ok({"Food": {"total": 10.0, "percentage": 100.0}})
    monkeypatch.setattr("requests.post", post)
    at = AppTest.from_string(API_CATEGORY_PAGE, default_timeout=60)
    at.run()

    click(at, "Get Analytics")

    url = post.call_args.args[0]
    assert url.endswith("/analytics/"), f"the page posts to {url}; the backend route is /analytics/"
    assert not at.exception, crashes(at)


def test_page_says_changes_last_only_for_this_visit(demo_dir):
    at = open_visit()

    texts = [str(e.value) for kind in ("info", "caption", "markdown", "warning") for e in getattr(at, kind)]

    # The full text: the hosting line also says "only for this visit".
    assert any(SESSION_NOTICE in t for t in texts), f"the page does not say: {SESSION_NOTICE!r}"
    assert not at.exception, at.exception


def test_page_says_where_it_runs_and_asks_for_no_real_personal_details(demo_dir):
    at = open_visit()

    texts = [str(e.value) for kind in ("info", "caption", "markdown", "warning") for e in getattr(at, kind)]

    assert any(HOSTING_NOTICE in t for t in texts), f"the page does not say: {HOSTING_NOTICE!r}"
    assert not at.exception, at.exception
