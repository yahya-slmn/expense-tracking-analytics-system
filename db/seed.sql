-- Sample rows for local use and for tests/integration.
-- Load once, after db/schema.sql, into an EMPTY expenses table:
--   mysql -u <user> -p expense_manager < db/seed.sql
-- Loading it twice duplicates the rows, and the integration tests expect
-- exactly one expense on 2024-08-15.
--
-- What tests/integration/test_db_helper_live.py expects:
--   2024-08-15 -> exactly one row: 10.00, Shopping, 'Bought potatoes'
--   9999-08-15 -> no rows
--   2099       -> no rows
--   2025-08    -> one row (99.00), kept apart from 2024-08 in the monthly totals

INSERT INTO expenses (expense_date, amount, category, notes) VALUES
    ('2024-08-01', 1200.00, 'Rent',          'Monthly apartment rent'),
    ('2024-08-01',   35.00, 'Food',          'Lunch with friends'),
    ('2024-08-02',   18.00, 'Food',          'Coffee and snacks'),
    ('2024-08-03',   75.00, 'Shopping',      'Clothing purchase'),
    ('2024-08-04',   60.00, 'Transport',     'Fuel refill'),
    ('2024-08-05',   40.00, 'Entertainment', 'Movie tickets'),
    ('2024-08-15',   10.00, 'Shopping',      'Bought potatoes'),
    ('2024-08-20',   18.00, 'Food',          'Coffee'),
    ('2024-09-01', 1300.00, 'Rent',          'Monthly apartment rent'),
    ('2024-09-03',   95.00, 'Shopping',      'Grocery shopping'),
    ('2024-09-05',   70.00, 'Transport',     'Fuel refill'),
    ('2024-09-16',   55.00, 'Entertainment', 'Bowling'),
    ('2025-08-10',   99.00, 'Food',          'Next year');
