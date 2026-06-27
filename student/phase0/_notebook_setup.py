"""Shared helpers for Phase 0 Step 1 API exploration notebooks."""
from __future__ import annotations

import os
from pathlib import Path


def find_project_root(start: Path | None = None) -> Path:
    p = (start or Path.cwd()).resolve()
    while p != p.parent and not (p / "pyproject.toml").exists():
        p = p.parent
    if not (p / "pyproject.toml").exists():
        raise RuntimeError("Could not find repo root (pyproject.toml). Launch Jupyter from the repo.")
    return p


def bootstrap() -> Path:
    """Load .env from repo root and return PROJECT_ROOT."""
    from dotenv import load_dotenv

    root = find_project_root()
    os.chdir(root)
    load_dotenv(root / ".env")
    return root


def check_key(name: str) -> str | None:
    val = os.getenv(name)
    if val:
        print(f"OK — {name} is set ({len(val)} characters)")
    else:
        print(f"NOT SET — add {name} to .env at repo root")
    return val


def campd_manifest_items(payload) -> list:
    """EPA bulk manifest may be a bare list or wrapped in {'items': [...]}."""
    if isinstance(payload, list):
        return payload
    return payload.get("items", [])
