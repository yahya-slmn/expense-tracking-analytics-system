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


def _load_sample():
    df = pd.read_csv(DATA_PATH)
    # The CSV stores dates as 8/1/2024; the app works with 2024-08-01.
    df["expense_date"] = pd.to_datetime(df["expense_date"], format="%m/%d/%Y").dt.strftime("%Y-%m-%d")
    return df


def get_expenses():
    """This visitor's expenses, starting from the sample CSV. Returns a copy."""
    if SESSION_KEY not in st.session_state:
        st.session_state[SESSION_KEY] = _load_sample()
    return st.session_state[SESSION_KEY].copy()


def set_expenses(df):
    """Replace this visitor's expenses. Only this session sees the change."""
    st.session_state[SESSION_KEY] = df.reset_index(drop=True)
