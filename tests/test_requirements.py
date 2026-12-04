"""Every package in the requirements files is pinned to one version and checked by hash."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def requirement_entries(path):
    """Requirement entries of a pip requirements file, with continuation lines joined."""
    entries, current = [], ""
    for raw in path.read_text().splitlines():
        line = raw.split(" #", 1)[0].strip() if not raw.lstrip().startswith("#") else ""
        if not line:
            continue
        current += " " + line.rstrip("\\").strip()
        if not line.endswith("\\"):
            entries.append(current.strip())
            current = ""
    if current.strip():
        entries.append(current.strip())
    return entries


@pytest.mark.parametrize("name", ["requirements.txt", "requirements-dev.txt"])
def test_every_requirement_is_pinned_and_hashed(name):
    entries = requirement_entries(ROOT / name)
    assert entries, f"{name} lists no packages"

    problems = []
    for entry in entries:
        if entry.startswith("-"):
            problems.append(f"option line; each file should list every package itself: {entry}")
            continue
        if not re.match(r"^[A-Za-z0-9._-]+(\[[^\]]+\])?==[^\s;]+", entry):
            problems.append(f"not pinned to one version: {entry}")
        if "--hash=sha256:" not in entry:
            problems.append(f"no sha256 hash: {entry.split()[0]}")
    assert not problems, f"{name}:\n" + "\n".join(problems)
