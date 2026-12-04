import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)
# The backend modules import each other by bare name (server.py does
# "import db_helper", db_helper.py does "from logging_setup import ..."),
# exactly as they do when uvicorn runs with --app-dir backend.
sys.path.insert(0, os.path.join(project_root, "backend"))


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: needs a live MySQL database; skipped unless DB_HOST is set",
    )
