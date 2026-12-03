-- Table used by backend/db_helper.py.
-- Load into an existing, empty database, e.g.:
--   mysql -u <user> -p expense_manager < db/schema.sql
-- InnoDB is required: saving a day relies on transactions (commit/rollback).

CREATE TABLE IF NOT EXISTS expenses (
    id           INT            NOT NULL AUTO_INCREMENT,
    expense_date DATE           NOT NULL,
    amount       DECIMAL(10, 2) NOT NULL,
    category     VARCHAR(255)   NOT NULL,
    notes        VARCHAR(255)   NOT NULL DEFAULT '',
    PRIMARY KEY (id),
    KEY idx_expenses_expense_date (expense_date)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
