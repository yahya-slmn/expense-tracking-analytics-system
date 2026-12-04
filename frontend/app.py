import streamlit as st
from add_update import add_update_tab
from analytics_by_category import analytics_category_tab
from analytics_by_months import analytics_months_tab
from demo_data import HOSTING_NOTICE, SESSION_NOTICE

st.title("Expense Tracking System")
st.info(SESSION_NOTICE)
st.caption(HOSTING_NOTICE)
tab1, tab2, tab3 = st.tabs(["Add/Update", "Analytics By Category", "Analytics By Months"])

with tab1:
    add_update_tab()
with tab2:
    analytics_category_tab()
with tab3:
    analytics_months_tab()
