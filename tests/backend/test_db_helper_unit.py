"""db_helper tests that need no MySQL server.

mysql.connector.connect is replaced by FakeDatabase.connect, which hands out
unittest.mock connections backed by a tiny in-memory table. Like MySQL with
autocommit off, a connection's changes are only kept once it commits, and a
rollback throws them away.
"""
import logging
from datetime import date
from unittest import mock

import mysql.connector
import pytest

import db_helper
import server

DAY = date(2024, 8, 15)
OTHER_DAY = date(2024, 8, 16)
POTATOES = (DAY, 10.0, "Shopping", "Bought potatoes")
BUS = (OTHER_DAY, 3.5, "Transport", "Bus ticket")


class FakeDatabase:
    def __init__(self, rows, fail_on_insert_number=None, fail_on_select=False, fail_on_rollback=False):
        self.committed = list(rows)
        self.connections = []
        self.fail_on_insert_number = fail_on_insert_number
        self.fail_on_select = fail_on_select
        self.fail_on_rollback = fail_on_rollback
        self.inserts_seen = 0

    def connect(self, **_settings):
        conn = mock.MagicMock(name=f"connection{len(self.connections) + 1}")
        working = {"rows": list(self.committed)}

        def execute(sql, params=()):
            verb = sql.split()[0].upper()
            if verb == "DELETE":
                working["rows"] = [r for r in working["rows"] if r[0] != params[0]]
            elif verb == "INSERT":
                self.inserts_seen += 1
                if self.inserts_seen == self.fail_on_insert_number:
                    raise mysql.connector.Error("simulated insert failure")
                working["rows"].append(tuple(params))
            elif verb == "SELECT" and self.fail_on_select:
                raise mysql.connector.Error("simulated select failure")

        def commit():
            self.committed = list(working["rows"])

        def rollback():
            if self.fail_on_rollback:
                raise mysql.connector.Error("simulated rollback failure")
            working["rows"] = list(self.committed)

        conn.cursor.return_value.execute.side_effect = execute
        conn.cursor.return_value.fetchall.return_value = []
        conn.commit.side_effect = commit
        conn.rollback.side_effect = rollback
        self.connections.append(conn)
        return conn


@pytest.fixture
def install(monkeypatch):
    def _install(db):
        monkeypatch.setattr(db_helper.mysql.connector, "connect", db.connect)
        return db
    return _install


def new_day(*rows):
    return [server.Expense(amount=a, category=c, notes=n) for a, c, n in rows]


def test_saving_a_day_uses_one_connection_and_one_commit(install):
    db = install(FakeDatabase([POTATOES, BUS]))

    server.add_or_update_expense(DAY, new_day((12.0, "Food", "Lunch"), (4.0, "Food", "Coffee")))

    assert len(db.connections) == 1, (
        f"the delete and the inserts for one day opened {len(db.connections)} connections; expected 1"
    )
    conn = db.connections[0]
    assert conn.commit.call_count == 1
    conn.close.assert_called_once()
    assert sorted(db.committed, key=str) == sorted(
        [BUS, (DAY, 12.0, "Food", "Lunch"), (DAY, 4.0, "Food", "Coffee")], key=str
    )


def test_failed_insert_rolls_back_and_nothing_is_lost(install):
    db = install(FakeDatabase([POTATOES, BUS], fail_on_insert_number=2))

    with pytest.raises(mysql.connector.Error):
        server.add_or_update_expense(DAY, new_day((12.0, "Food", "Lunch"), (4.0, "Food", "Coffee")))

    assert db.committed == [POTATOES, BUS], (
        f"a failed save changed the stored rows: {db.committed}"
    )
    for conn in db.connections:
        conn.commit.assert_not_called()
        conn.close.assert_called_once()
    assert any(conn.rollback.called for conn in db.connections), "no rollback after the failed insert"


def test_get_db_cursor_rolls_back_and_closes_on_error(install):
    db = install(FakeDatabase([POTATOES]))

    with pytest.raises(RuntimeError):
        with db_helper.get_db_cursor(commit=True) as cursor:
            cursor.execute("DELETE FROM expenses WHERE expense_date = %s", (DAY,))
            raise RuntimeError("boom")

    conn = db.connections[0]
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()
    assert db.committed == [POTATOES]


def test_failed_rollback_keeps_the_original_error_and_logs_it(install, caplog):
    db = install(FakeDatabase([POTATOES], fail_on_insert_number=1, fail_on_rollback=True))
    caplog.set_level(logging.DEBUG, logger="db_helper")

    with pytest.raises(mysql.connector.Error) as raised:
        server.add_or_update_expense(DAY, new_day((12.0, "Food", "Lunch")))

    assert "simulated insert failure" in str(raised.value), (
        f"the rollback failure replaced the original error: {raised.value}"
    )
    assert "rollback failed" in caplog.text.lower(), "the rollback failure was not logged"
    db.connections[0].close.assert_called_once()
    assert db.committed == [POTATOES]


def test_failed_rollback_log_has_no_error_message_or_traceback(install, caplog):
    # A database error message can quote the rejected value (e.g. part of a note),
    # so only class names and error numbers may reach the log.
    install(FakeDatabase([POTATOES], fail_on_insert_number=1, fail_on_rollback=True))
    caplog.set_level(logging.DEBUG, logger="db_helper")

    with pytest.raises(mysql.connector.Error):
        server.add_or_update_expense(DAY, new_day((12.0, "Food", "Lunch")))

    assert "rollback failed" in caplog.text.lower(), "the rollback failure was not logged"
    assert "simulated insert failure" not in caplog.text, (
        f"the original error's message reached the log:\n{caplog.text}"
    )
    assert "simulated rollback failure" not in caplog.text, (
        f"the rollback error's message reached the log:\n{caplog.text}"
    )
    assert "Traceback" not in caplog.text, f"a traceback reached the log:\n{caplog.text}"
    assert all(r.exc_info is None for r in caplog.records), "a log record carries exception info"


def test_connection_is_closed_when_a_read_fails(install):
    db = install(FakeDatabase([POTATOES], fail_on_select=True))

    with pytest.raises(mysql.connector.Error):
        db_helper.fetch_expenses_for_date(DAY)

    db.connections[0].close.assert_called_once()


def test_monthly_totals_are_grouped_by_year_and_month(install):
    db = install(FakeDatabase([]))

    db_helper.fetch_expenses_by_months()

    sql = " ".join(db.connections[0].cursor.return_value.execute.call_args.args[0].split()).upper()
    assert "GROUP BY YEAR(EXPENSE_DATE), MONTH(EXPENSE_DATE)" in sql, (
        f"monthly totals add up the same month of different years: {sql}"
    )
    assert "YEAR(EXPENSE_DATE) AS YEAR" in sql


def test_notes_text_is_not_logged(install, caplog):
    install(FakeDatabase([]))
    caplog.set_level(logging.DEBUG, logger="db_helper")

    server.add_or_update_expense(DAY, new_day((5.0, "Other", "private-note-7f3a")))

    assert caplog.records, "expected db_helper to log the save"
    assert "private-note-7f3a" not in caplog.text
