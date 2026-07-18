#!/usr/bin/env python3
"""Clone and pin the public benchmark repositories."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKSPACES = ROOT / ".workspaces"
REPOS = json.loads((ROOT / "bench" / "repos.json").read_text())


def run(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        args,
        cwd=cwd,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return result.stdout.strip()


def setup(slug: str, spec: dict[str, str]) -> None:
    target = WORKSPACES / slug
    if not (target / ".git").exists():
        print(f"cloning {spec['label']} -> {target}")
        run("git", "clone", "--filter=blob:none", "--no-checkout", spec["url"], str(target))
    else:
        print(f"reusing {target}")

    commit = spec["commit"]
    try:
        run("git", "cat-file", "-e", f"{commit}^{{commit}}", cwd=target)
    except subprocess.CalledProcessError:
        run("git", "fetch", "--depth", "1", "origin", commit, cwd=target)
    run("git", "checkout", "--detach", "--force", commit, cwd=target)
    actual = run("git", "rev-parse", "HEAD", cwd=target)
    if actual != commit:
        raise RuntimeError(f"{slug}: expected {commit}, got {actual}")
    print(f"pinned {slug} at {actual[:12]}")


def main() -> None:
    WORKSPACES.mkdir(parents=True, exist_ok=True)
    for slug, spec in REPOS.items():
        setup(slug, spec)


if __name__ == "__main__":
    main()

