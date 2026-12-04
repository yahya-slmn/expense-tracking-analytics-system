import mysql.connector
from contextlib import contextmanager
from logging_setup import setup_logger
import os

logger = setup_logger('db_helper')


def _error_label(error):
    """The error's class name and MySQL error number, never its message."""
    errno = getattr(error, "errno", None)
    return type(error).__name__ if errno is None else f"{type(error).__name__} (errno {errno})"


@contextmanager
def get_db_cursor(commit=False):
    """Yield a cursor on a new connection.

    With commit=True, everything done with the cursor is committed once at the
    end. On any error the work is rolled back and the error is raised again.
    The cursor and the connection are always closed.
    """
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            yield cursor
            if commit:
                connection.commit()
        except BaseException as error:
            try:
                connection.rollback()
            except Exception as rollback_error:
                # Keep the error that caused the rollback; only log this one.
                # Log class names and MySQL error numbers only: no message and no
                # traceback, because a database error message can quote the data.
                logger.error(
                    f"Rollback failed: {_error_label(rollback_error)} "
                    f"after {_error_label(error)}"
                )
            raise
        finally:
            cursor.close()
    finally:
        connection.close()


def fetch_expenses_for_date(expense_date):
    logger.info(f"fetch_expenses_for_date called with {expense_date}")
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM expenses WHERE expense_date = %s", (expense_date,))
        expenses = cursor.fetchall()
        return expenses

def fetch_expenses_by_months():
    logger.info("fetch_expenses_by_months")
    with get_db_cursor() as cursor:
        cursor.execute("""
                SELECT YEAR(expense_date) AS year,
                MONTH(expense_date) AS month,
                SUM(amount) AS total_expense
                FROM expenses
                GROUP BY YEAR(expense_date), MONTH(expense_date)
                ORDER BY YEAR(expense_date), MONTH(expense_date);
                """)
        expenses = cursor.fetchall()
        # expenses = [{"month": expense[0], "total_expense": float(expense[1])} for expense in expenses]
        return expenses


def delete_expenses_for_date(expense_date):
    logger.info(f"delete_expenses_for_date called with {expense_date}")
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM expenses WHERE expense_date = %s", (expense_date,))


def insert_expense(expense_date, amount, category, notes):
    logger.info(f"insert_expense called with date: {expense_date}, amount: {amount}, category: {category}")
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO expenses (expense_date, amount, category, notes) VALUES (%s, %s, %s, %s)",
            (expense_date, amount, category, notes)
        )


def replace_expenses_for_date(expense_date, expenses):
    """Replace all expenses of one day in a single transaction.

    expenses is a list of (amount, category, notes). The delete and the inserts
    run on one connection and are committed once; if any of them fails, the
    day is left exactly as it was.
    """
    logger.info(f"replace_expenses_for_date called with {expense_date}, {len(expenses)} expenses")
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM expenses WHERE expense_date = %s", (expense_date,))
        for amount, category, notes in expenses:
            cursor.execute(
                "INSERT INTO expenses (expense_date, amount, category, notes) VALUES (%s, %s, %s, %s)",
                (expense_date, amount, category, notes)
            )


def fetch_expense_summary(start_date,end_date):
    logger.info(f"fetch_expense_summary called with start_date: {start_date}, end_date: {end_date}")
    with get_db_cursor() as cursor:
        cursor.execute(
            """
                select category, sum(amount) as total 
                from expenses
                where expense_date 
                between %s and %s
                group by category
                ;
            """,(start_date, end_date)
        )
        data = cursor.fetchall()
        return data

if __name__ == "__main__":
    expenses = fetch_expenses_for_date("2024-09-30")
    for expense in expenses:
        print(expense)
    # delete_expenses_for_date("2024-03-27")
    summary = fetch_expense_summary("2024-08-01","2024-08-05")
    for record in summary:
        print(record)