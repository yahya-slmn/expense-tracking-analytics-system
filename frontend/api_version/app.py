"""Streamlit page for the FastAPI + MySQL version.

Needs the backend running on http://localhost:8000 (see README).
Run from the repository root: streamlit run frontend/api_version/app.py
"""
import streamlit as st
from add_update_api import add_update_tab
from analytics_by_category_api import analytics_category_tab
from analytics_by_months_api import analytics_months_tab

st.title("Expense Tracking System")
tab1, tab2, tab3 = st.tabs(["Add/Update", "Analytics By Category", "Analytics By Months"])

with tab1:
    add_update_tab()
with tab2:
    analytics_category_tab()
with tab3:
    analytics_months_tab()
