#!/usr/bin/env python3
"""Prepare a local-only ChunkHound index outside Harbor trial containers.

This intentionally installs neither a model nor a runtime in a trial.  The
Crux hook remains FTS-only unless a caller has both this prepared project and
the ChunkHound CLI available locally.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse


PINNED_CHUNKHOUND_COMMIT = "7535fac543bee0bc27594f68392ebdc12ed56905"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}


def local_endpoint(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme != "http" or parsed.hostname not in LOCAL_HOSTS:
        raise argparse.ArgumentTypeError(
            "endpoint must be an http URL on localhost, 127.0.0.1, ::1, or host.docker.internal"
        )
    return value.rstrip("/")


def install_pinned_tool(source: Path, timeout: int) -> None:
    if subprocess.run(["git", "-C", str(source), "status", "--porcelain"], capture_output=True, text=True).stdout:
        raise RuntimeError(f"refusing dirty ChunkHound source {source}")
    commit = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != PINNED_CHUNKHOUND_COMMIT:
        raise RuntimeError(f"expected ChunkHound {PINNED_CHUNKHOUND_COMMIT}, got {commit}")
    subprocess.run(
        ["uv", "tool", "install", "--force", str(source)],
        check=True,
        timeout=timeout,
    )


def verify_checkout(repo: Path, expected_revision: str) -> None:
    revision = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != expected_revision:
        raise RuntimeError(f"expected repository {expected_revision}, got {revision}")
    changed = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True
    ).stdout.splitlines()
    if any(line != "?? .chunkhound.json" for line in changed):
        raise RuntimeError(f"refusing dirty repository {repo}")


def write_config(repo: Path, endpoint: str, model: str) -> Path:
    path = repo / ".chunkhound.json"
    config = {
        "embedding": {
            "provider": "openai",
            "model": model,
            "base_url": endpoint,
        },
        "database": {"path": str(repo / ".chunkhound" / "db")},
    }
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise RuntimeError(f"cannot verify existing {path}: {error}") from error
        if existing != config:
            raise RuntimeError(f"refusing to replace different {path}")
        return path
    path.write_text(
        json.dumps(config, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path, help="Disposable local checkout to index")
    parser.add_argument("--expected-revision", required=True, help="Exact Git revision to index")
    parser.add_argument("--source", type=Path, help="Pinned local ChunkHound fork")
    parser.add_argument("--install", action="store_true", help="Install the pinned fork before indexing")
    parser.add_argument("--endpoint", type=local_endpoint, default="http://127.0.0.1:11434/v1")
    parser.add_argument("--model", default="mxbai-embed-large:latest")
    parser.add_argument("--install-timeout", type=int, default=900)
    parser.add_argument("--index-timeout", type=int, default=900)
    args = parser.parse_args()

    repo = args.repo.resolve()
    if not (repo / ".git").exists():
        parser.error(f"{repo} is not a Git checkout")
    verify_checkout(repo, args.expected_revision)
    started = time.monotonic()
    if args.install:
        if args.source is None:
            parser.error("--install requires --source")
        install_pinned_tool(args.source.resolve(), args.install_timeout)
    else:
        subprocess.run(["chunkhound", "--version"], check=True, timeout=10)
    config = write_config(repo, args.endpoint, args.model)
    try:
        subprocess.run(
            ["chunkhound", "index", str(repo)],
            cwd=repo,
            check=True,
            timeout=args.index_timeout,
        )
        (repo / ".chunkhound" / "crux-index-revision").write_text(
            args.expected_revision + "\n", encoding="utf-8"
        )
    except BaseException:
        config.unlink(missing_ok=True)
        raise
    elapsed = time.monotonic() - started
    print(f"prepared local ChunkHound index in {elapsed:.1f}s")
    print(
        f"CRUX_CHUNKHOUND=1 CRUX_CHUNKHOUND_ROOT={repo} "
        f"CRUX_CHUNKHOUND_REVISION={args.expected_revision}"
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"ChunkHound preparation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
