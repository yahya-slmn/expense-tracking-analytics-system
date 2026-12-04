"""Expense data for the public demo.

Each visitor gets a private copy of data/sample_expenses.csv, kept in
st.session_state. Nothing is ever written back to the file, so visitors never
see or overwrite each other's entries.
"""
import os

import pandas as pd
import streamlit as st

DATA_PATH = os.path.join("data", "sample_expenses.csv")
SESSION_KEY = "expenses"
SESSION_NOTICE = (
    "This is a demo: your changes last only for this visit and no one else sees them. "
    "Reloading the page starts again from the sample data."
)
HOSTING_NOTICE = (
    "This app keeps what you type only for this visit; the page runs on a hosting service. "
    "Please don't enter real personal details."
)


def _load_sample():
    """Read the sample CSV; return (expenses, number of rows skipped).

    Dates may be written as 8/1/2024 or 2024-08-01; the app works with
    2024-08-01. Rows whose date is in neither format are skipped.
    """
    df = pd.read_csv(DATA_PATH)
    raw = df["expense_date"].astype(str).str.strip()
    dates = pd.to_datetime(raw, format="%m/%d/%Y", errors="coerce")
    dates = dates.fillna(pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce"))
    readable = dates.notna()
    df = df[readable].copy()
    df["expense_date"] = dates[readable].dt.strftime("%Y-%m-%d")
    return df.reset_index(drop=True), int((~readable).sum())


def get_expenses():
    """This visitor's expenses, starting from the sample CSV. Returns a copy."""
    if SESSION_KEY not in st.session_state:
        expenses, skipped = _load_sample()
        st.session_state[SESSION_KEY] = expenses
        if skipped:
            st.warning(f"{skipped} row(s) in the sample data had an unreadable date and were skipped.")
    return st.session_state[SESSION_KEY].copy()


def set_expenses(df):
    """Replace this visitor's expenses. Only this session sees the change."""
    st.session_state[SESSION_KEY] = df.reset_index(drop=True)
