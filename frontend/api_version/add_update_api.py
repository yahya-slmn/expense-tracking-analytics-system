import streamlit as st
from datetime import datetime
import requests

API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 10  # give up on the backend instead of hanging the page

def add_update_tab():
    selected_date = st.date_input("Enter Date", datetime(2024, 8, 1), label_visibility="collapsed")
    # If the day does not load, stop: saving the form would replace the day's
    # expenses with whatever is typed.
    try:
        response = requests.get(f"{API_URL}/expenses/{selected_date}", timeout=TIMEOUT_SECONDS)
    except requests.RequestException:
        st.error("Could not reach the backend; failed to retrieve expenses")
        return
    if response.status_code != 200:
        st.error("Failed to retrieve expenses")
        return
    existing_expenses = response.json()

    categories = ["Rent", "Food", "Shopping", "Entertainment", "Transport", "Other"]

    with st.form(key="expense_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.text("Amount")
        with col2:
            st.text("Category")
        with col3:
            st.text("Notes")

        expenses = []

        for i in range(5):

            if i < len(existing_expenses):

                amount = existing_expenses[i]["amount"]
                category = existing_expenses[i]["category"]
                notes = existing_expenses[i]["notes"]
            else:
                amount = 0.0
                category = "Shopping"
                notes = ""

            col1, col2, col3 = st.columns(3)
            with col1:
                amount_input = st.number_input(label="Amount", min_value=0.0, step=1.0, value=amount,
                                               key=f"amount_{i}_{selected_date}", label_visibility="collapsed")
            with col2:
                category_input = st.selectbox(label="category", options=categories, index=categories.index(category),
                                              key=f"category_{i}_{selected_date}", label_visibility="collapsed")
            with col3:
                notes_input = st.text_input(label="notes", value=notes, key=f"notes_{i}_{selected_date}",
                                            label_visibility="collapsed")

            expenses.append({
                'amount': amount_input,
                'category': category_input,
                'notes': notes_input
            })
        submit_button = st.form_submit_button()
        if submit_button:
            filtered_expenses = [expense for expense in expenses if expense['amount'] > 0.0]
            try:
                response = requests.post(f"{API_URL}/expenses/{selected_date}", json=filtered_expenses,
                                         timeout=TIMEOUT_SECONDS)
            except requests.RequestException:
                # After a timeout the backend may still have saved the day.
                st.error("Could not confirm the save: the backend did not answer. "
                         "Reload the day to check what was saved.")
                return
            if response.status_code == 200:
                st.success("Expenses updated Successfully")
            else:
                st.error("Failed to update expenses")

