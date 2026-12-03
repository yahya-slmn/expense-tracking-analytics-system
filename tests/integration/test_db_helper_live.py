"""Tests that talk to a real MySQL database.

They are skipped unless DB_HOST is set. To run them, load db/schema.sql and
db/seed.sql into an empty database (see README) and set DB_HOST, DB_USER,
DB_PASSWORD and DB_NAME.
"""
import os

import pytest

import db_helper

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.getenv("DB_HOST"), reason="needs a live MySQL database: set DB_HOST"),
]


def test_fetch_expenses_for_date_aug_15():
    expenses = db_helper.fetch_expenses_for_date("2024-08-15")

    assert len(expenses) == 1
    assert expenses[0]['amount'] == 10.0
    assert expenses[0]['category'] == 'Shopping'
    assert expenses[0]['notes'] == 'Bought potatoes'

def test_fetch_expenses_for_date_invalid_date():
    expenses = db_helper.fetch_expenses_for_date("9999-08-15")

    assert len(expenses) == 0

def test_fetch_expenses_by_months_keeps_years_apart():
    totals = {(row['year'], row['month']): row['total_expense'] for row in db_helper.fetch_expenses_by_months()}

    assert totals[(2025, 8)] == 99.0
    assert (2024, 8) in totals

def test_fetch_expense_summary_invalid_range():
    summary = db_helper.fetch_expense_summary("2099-02-28", "2099-92-12")
    assert len(summary) == 0
