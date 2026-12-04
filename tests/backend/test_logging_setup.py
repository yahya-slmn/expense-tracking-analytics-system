"""server.log must not grow without limit."""
import logging
from logging.handlers import RotatingFileHandler

import pytest

from logging_setup import setup_logger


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
