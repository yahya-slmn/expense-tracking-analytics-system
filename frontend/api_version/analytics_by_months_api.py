import streamlit as st
from datetime import datetime
import requests
import pandas as pd
import calendar

API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 10  # give up on the backend instead of hanging the page


def analytics_months_tab():
    st.title("Expense Breakdown By Months")
    try:
        responses = requests.get(f"{API_URL}/analytics_by_months/", timeout=TIMEOUT_SECONDS)
    except requests.RequestException:
        st.error("Could not reach the backend; no expense data available")
        return

    if responses.status_code != 200:
        st.error("No expense data available")
        return
    response = responses.json()

    data = {
        "Month Name": [f'{calendar.month_name[item["month"]]} {item["year"]}' for item in response],
        "Total": [item["total_expense"] for item in response]
    }

    df = pd.DataFrame(data)
    chart_df = df.copy()  # keep numbers
    df.index = [f'{item["year"]}-{item["month"]:02d}' for item in response]
    df["Total"] = df["Total"].map("{:.2f}".format)

    # sort=False keeps date order; the default sorts the labels alphabetically.
    st.bar_chart(data=chart_df.set_index("Month Name")['Total'], width="stretch", sort=False)

    st.table(df)
