import streamlit as st
from datetime import datetime
import requests
import pandas as pd


API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 10  # give up on the backend instead of hanging the page

def analytics_category_tab():
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", datetime(2024, 8, 1))
    with col2:
        end_date = st.date_input("End Date", datetime(2024, 8, 5))

    if st.button("Get Analytics"):
        payload = {
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d")
        }

        try:
            response = requests.post(f"{API_URL}/analytics/", json=payload, timeout=TIMEOUT_SECONDS)
        except requests.RequestException:
            st.error("Could not reach the backend; no expense data available")
            return
        if response.status_code != 200:
            st.error("No expense data available")
            return
        response = response.json()

        data = {
            "Category": list(response.keys()),
            "Total": [response[category]["total"] for category in response],
            "Percentage": [response[category]["percentage"] for category in response]
        }
        df = pd.DataFrame(data)
        df_sorted = df.sort_values(by=["Percentage"], ascending=False)

        st.title("Expense Breakdown By Category")

        # sort=False keeps the percentage order; the default sorts the labels alphabetically.
        st.bar_chart(data = df_sorted.set_index("Category")['Percentage'], width="stretch", sort=False)

        df_sorted["Total"] = df_sorted["Total"].map("{:.2f}".format)
        df_sorted["Percentage"] = df_sorted["Percentage"].map("{:.2f}".format)
        st.table(df_sorted)
