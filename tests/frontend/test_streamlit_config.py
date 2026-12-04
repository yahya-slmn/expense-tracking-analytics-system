"""Streamlit settings for the app, read from .streamlit/config.toml at the repository root."""
import tomllib
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / ".streamlit" / "config.toml"


def test_usage_statistics_are_not_sent_to_streamlit():
    assert CONFIG.is_file(), f"missing {CONFIG}: Streamlit's default sends usage statistics"
    settings = tomllib.loads(CONFIG.read_text())

    assert settings.get("browser", {}).get("gatherUsageStats") is False, (
        f"browser.gatherUsageStats is not false in {CONFIG}: {settings}"
    )
