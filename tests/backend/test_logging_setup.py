"""server.log must not grow without limit, and .gitignore keeps private and generated files
(logs, .env files, Streamlit secrets, virtual environments) out of git while files that belong
in the repository (.env.example, .streamlit/config.toml) stay in."""
import logging
import subprocess
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pytest

from logging_setup import setup_logger

ROOT = Path(__file__).resolve().parents[2]


def git_ignores(name):
    # --no-index: check the ignore rules even if the file does not exist or is tracked.
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--quiet", name],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode in (0, 1), f"git check-ignore failed: {result.stderr}"
    return result.returncode == 0


@pytest.mark.parametrize("name", [
    "server.log", "server.log.1", "server.log.2", "server.log.3",  # the log and its rotated files
    ".env", ".env.local", ".env.production",                       # database settings
    ".streamlit/secrets.toml",                                     # Streamlit secrets
    ".venv/bin/python", ".venv-tools/bin/uv",                      # virtual environments
])
def test_private_and_generated_files_are_git_ignored(name):
    assert git_ignores(name), f"{name} is not ignored by .gitignore"


@pytest.mark.parametrize("name", [".env.example", "server.logic.py", ".streamlit/config.toml"])
def test_files_meant_for_the_repository_are_not_git_ignored(name):
    assert not git_ignores(name), f"{name} is ignored by .gitignore but belongs in the repository"


@pytest.fixture
def logger_in(tmp_path):
    made = []

    def _make():
        logger = setup_logger(f"test-rotation-{tmp_path.name}", log_file=str(tmp_path / "server.log"))
        made.append(logger)
        return logger

    yield _make
    for logger in made:
        for handler in list(logger.handlers):
            handler.close()
            logger.removeHandler(handler)


def test_server_log_is_size_limited_and_rotated(tmp_path, logger_in):
    logger = logger_in()

    handlers = [h for h in logger.handlers if isinstance(h, logging.FileHandler)]
    assert handlers, "setup_logger added no file handler"
    handler = handlers[0]
    assert isinstance(handler, RotatingFileHandler), (
        f"server.log uses {type(handler).__name__}, which grows without limit"
    )
    assert handler.maxBytes > 0 and handler.backupCount > 0, (
        f"rotation is off: maxBytes={handler.maxBytes}, backupCount={handler.backupCount}"
    )

    line = "x" * 1000
    for _ in range(handler.maxBytes // 1000 * (handler.backupCount + 2)):
        logger.info(line)

    log = tmp_path / "server.log"
    assert log.stat().st_size <= handler.maxBytes
    kept = sorted(p.name for p in tmp_path.glob("server.log*"))
    assert len(kept) == handler.backupCount + 1, f"expected the log plus {handler.backupCount} old files: {kept}"
