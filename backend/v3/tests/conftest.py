"""Pytest conftest — boots backend env vars from backend/.env so route
modules that bind Mongo at import time can be imported by tests.
"""
from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv_minimal(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


# Load /app/backend/.env once at test-collection time.
_HERE = Path(__file__).resolve()
for parent in [*_HERE.parents]:
    candidate = parent / "backend" / ".env"
    if candidate.is_file():
        _load_dotenv_minimal(candidate)
        break
    candidate = parent / ".env"
    if candidate.is_file() and candidate.parent.name == "backend":
        _load_dotenv_minimal(candidate)
        break
