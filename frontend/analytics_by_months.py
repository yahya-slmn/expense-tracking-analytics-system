import streamlit as st
import pandas as pd
import calendar

from demo_data import get_expenses


def analytics_months_tab():

    st.title("Expense Breakdown By Months")

    df = get_expenses()

    df["expense_date"] = pd.to_datetime(df["expense_date"])

    df["year"] = df["expense_date"].dt.year
    df["month"] = df["expense_date"].dt.month

    grouped = df.groupby(["year", "month"])["amount"].sum().reset_index()

    grouped["Month Name"] = grouped.apply(
        lambda row: f"{calendar.month_name[int(row['month'])]} {int(row['year'])}", axis=1
    )

    chart_df = grouped.copy()

    grouped["amount"] = grouped["amount"].map("{:.2f}".format)

    st.bar_chart(
        chart_df.set_index("Month Name")["amount"],
        width="stretch",
        sort=False,  # keep date order; the default sorts the labels alphabetically
    )

    grouped = grouped.rename(columns={"amount": "Total"})

    st.table(grouped[["Month Name", "Total"]])