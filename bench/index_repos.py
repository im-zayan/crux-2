#!/usr/bin/env python3
"""Build Crux indexes for every pinned workspace."""

from __future__ import annotations

import json
from pathlib import Path

from crux.index import build


ROOT = Path(__file__).resolve().parents[1]
REPOS = json.loads((ROOT / "bench" / "repos.json").read_text())


def main() -> None:
    for slug in REPOS:
        repo = ROOT / ".workspaces" / slug
        if not (repo / ".git").exists():
            raise SystemExit(f"missing {repo}; run npm run repos:setup first")
        build(repo, ROOT / ".cache" / "indexes" / f"{slug}.sqlite3")


if __name__ == "__main__":
    main()

