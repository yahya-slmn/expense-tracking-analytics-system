<div align="center">

# Expense Tracking Analytics System

Expense tracking and analytics app built with Python, Streamlit, FastAPI and MySQL.

[![Live Demo](https://img.shields.io/badge/Live-Demo-brightgreen?style=for-the-badge&logo=streamlit)](https://expense-tracking-analytics.streamlit.app/)

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)

</div>

---

# Two versions in this repository

| | Live demo | FastAPI + MySQL version |
|---|---|---|
| Page | `frontend/app.py` | `frontend/api_version/app.py` |
| Data | `data/sample_expenses.csv` | MySQL, through the FastAPI backend in `backend/` |
| Saving | Kept only for your visit (in Streamlit session state); the CSV is never written | Stored in MySQL |
| Needs | Python only | Python, a MySQL server, the backend running |

**The live demo** on Streamlit Community Cloud runs `frontend/app.py` on the sample data in
`data/sample_expenses.csv`. It does not use the FastAPI backend or MySQL. Each visitor starts
from the same sample data; what you add or change lasts only for your visit, no one else sees
it, and reloading the page starts again from the sample data.

**The FastAPI + MySQL version** is `frontend/api_version/` together with `backend/`. The
Streamlit page calls the FastAPI backend over HTTP, and the backend reads and writes a MySQL
database.

---

# Run it locally

You need Python 3.11 or newer (tested with 3.11). Run every command from the repository root.

```bash
git clone https://github.com/yahya-slmn/expense-tracking-analytics-system.git
cd expense-tracking-analytics-system
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## A. The live demo (CSV, no database)

```bash
.venv/bin/streamlit run frontend/app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501.

## B. The FastAPI + MySQL version

> **For local use only.** The FastAPI backend has no sign-in: anyone who can reach it can
> read, replace and delete expenses (`POST /expenses/{date}` overwrites a whole day). Run it
> bound to `127.0.0.1` as shown below, and do not expose it to a network or the internet.

1. Create a database and load the table and sample rows (once, into an empty database):

   ```bash
   mysql -u <user> -p -e "CREATE DATABASE IF NOT EXISTS expense_manager"
   mysql -u <user> -p expense_manager < db/schema.sql
   mysql -u <user> -p expense_manager < db/seed.sql
   ```

   `db/seed.sql` inserts plain rows: loading it twice duplicates them.

2. Set the database settings as environment variables in the shell that runs the backend.
   The code reads them with `os.getenv`; it does not load a `.env` file.

   ```bash
   export DB_HOST=localhost
   export DB_USER=<user>
   export DB_PASSWORD=<password>
   export DB_NAME=expense_manager
   ```

3. Start the backend (it writes its log to `server.log` in the current folder; at 1 MB the log
   is rotated and only the 3 most recent old files are kept):

   ```bash
   .venv/bin/uvicorn server:app --app-dir backend --host 127.0.0.1 --port 8000
   ```

4. In a second terminal, start the page:

   ```bash
   .venv/bin/streamlit run frontend/api_version/app.py --server.address 127.0.0.1
   ```

   The page expects the backend at http://localhost:8000.

---

# Tests

`requirements.txt` pins the exact versions the app was tested with; pytest is in
`requirements-dev.txt`.

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -v -rs
```

- `tests/backend/` tests `backend/db_helper.py` with a fake MySQL connection (`unittest.mock`), so no
  database is needed. They check that saving one day is a single transaction that is rolled back if
  any insert fails, that connections are always closed, and that notes are not written to the log.
- `tests/frontend/` runs the demo page in-process with Streamlit's `AppTest` and checks that saving
  never writes `data/sample_expenses.csv` and that one visitor never sees another's entries.
- `tests/integration/` needs a real MySQL database loaded with `db/schema.sql` and `db/seed.sql`.
  These tests are skipped unless `DB_HOST` is set; set the four `DB_*` variables above to run them.

---

# Features

- Add and update the expenses of a day (up to five per day)
- Spending by category for a date range, with percentages
- Spending by month
- Interactive charts and tables (Streamlit)
- FastAPI REST backend with MySQL storage (API version)
- Saving a day is one database transaction: all or nothing
- Backend logging (notes text is not logged)

---

# Tech Stack

## Backend (API version)
- Python
- FastAPI
- MySQL (mysql-connector-python)

## Frontend
- Streamlit
- Pandas
- Requests (API version only)

---

# Project Structure

```txt
expense-tracking-analytics-system/
│
├── backend/                  # FastAPI + MySQL (API version)
│   ├── db_helper.py
│   ├── logging_setup.py
│   └── server.py
│
├── data/
│   └── sample_expenses.csv   # sample data for the live demo (read only)
│
├── db/
│   ├── schema.sql            # expenses table
│   └── seed.sql              # sample rows, incl. those the integration tests expect
│
├── frontend/
│   ├── app.py                # live demo page
│   ├── demo_data.py          # per-visit copy of the sample data
│   ├── add_update.py
│   ├── analytics_by_category.py
│   ├── analytics_by_months.py
│   │
│   └── api_version/          # pages that call the FastAPI backend
│       ├── app.py
│       ├── add_update_api.py
│       ├── analytics_by_category_api.py
│       └── analytics_by_months_api.py
│
├── screenshots/
│
├── tests/
│   ├── backend/              # no database needed
│   ├── frontend/             # no database needed
│   ├── integration/          # needs MySQL; skipped unless DB_HOST is set
│   └── conftest.py
│
├── .streamlit/
│   └── config.toml           # Streamlit settings: usage statistics off
│
├── .env.example              # the four DB_* variables (API version)
├── .gitignore
├── README.md
├── requirements.txt          # app (what Streamlit Cloud installs)
└── requirements-dev.txt      # app + pytest
```

---

# System Architecture

```mermaid
graph TD
    subgraph "Live demo"
        A[Streamlit: frontend/app.py] --> D[data/sample_expenses.csv, read once per visit]
        A --> S[Streamlit session state: this visit's changes]
    end
    subgraph "API version"
        B[Streamlit: frontend/api_version/app.py] -->|HTTP| C[FastAPI: backend/server.py]
        C --> M[(MySQL)]
    end
```

---

# Project Screenshots

## Dashboard Overview
![Dashboard Overview](screenshots/dashboard_overview.png)

---

## Monthly Analytics
![Monthly Analytics](screenshots/monthly_analytics.png)

---

## Category Analysis
![Category Analysis](screenshots/category_analysis.png)

---

# Skills Demonstrated

- Backend API Development
- Data Analytics Workflows
- REST API Integration
- Database Management
- Frontend Dashboard Development
- Financial Data Analysis
- Python Application Development
- Data Visualization
- Client-Server Architecture
- Environment Variable Management

---

# API Workflow

In the API version, the Streamlit page uses `requests` to call these FastAPI endpoints:

- `GET /expenses/{date}`: the expenses of one day
- `POST /expenses/{date}`: replace the expenses of one day (one transaction)
- `POST /analytics/`: totals and percentages by category for a date range
- `GET /analytics_by_months/`: totals by year and month

---

# Future Improvements

- User authentication & authorization
- Cloud database deployment
- Docker containerization
- AI-powered spending insights
- Budget forecasting & anomaly detection
- Exportable PDF financial reports
- Role-based dashboard access
- Real-time analytics monitoring

---

# Connect With Me

- LinkedIn: https://www.linkedin.com/in/yahya-sleiman-6b742a356
- Portfolio: https://yahya-datafolio.netlify.app/
- GitHub: https://github.com/yahya-slmn

---

# Author

## Yahya Sleiman

Data Analyst | BI Developer | Python Analytics Enthusiast

---

# Repository Notes

This repository is intended for educational and portfolio purposes.

Database credentials are read from environment variables and are not included in this repository.
