#!/usr/bin/env python3
"""Build a compact SQLite FTS index for codebase evidence retrieval."""

from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import subprocess
from pathlib import Path


TEXT_EXTENSIONS = {
    ".adoc", ".c", ".cc", ".cfg", ".conf", ".cpp", ".cs", ".css", ".csv",
    ".graphql", ".groovy", ".h", ".html", ".java", ".js", ".json", ".jsx",
    ".kt", ".md", ".mdx", ".properties", ".py", ".rb", ".rs", ".scss",
    ".sh", ".sql", ".toml", ".ts", ".tsx", ".txt", ".xml", ".yaml", ".yml",
}
MAX_BYTES = 900_000
CHUNKHOUND_INDEX_TIMEOUT_SECONDS = 600


def tracked_files(repo: Path) -> list[Path]:
    output = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=repo, text=False
    )
    result: list[Path] = []
    for raw in output.split(b"\0"):
        if not raw:
            continue
        rel = Path(os.fsdecode(raw))
        path = repo / rel
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        try:
            if path.stat().st_size <= MAX_BYTES:
                result.append(rel)
        except OSError:
            continue
    return result


def maybe_index_chunkhound(repo: Path) -> None:
    """Build a separately prepared local semantic index only when requested.

    ChunkHound owns its vectors and batching.  Its sizable runtime is purposely
    not installed by Harbor trials; a host preparation step opts in explicitly.
    """
    if os.environ.get("CRUX_CHUNKHOUND_INDEX") != "1":
        return
    if not shutil.which("chunkhound"):
        print("ChunkHound unavailable; keeping FTS-only index", flush=True)
        return
    if not (repo / ".chunkhound.json").is_file():
        print("ChunkHound has no local config; keeping FTS-only index", flush=True)
        return
    try:
        timeout = min(
            max(int(os.environ.get("CRUX_CHUNKHOUND_INDEX_TIMEOUT", "600")), 1),
            CHUNKHOUND_INDEX_TIMEOUT_SECONDS,
        )
    except ValueError:
        timeout = CHUNKHOUND_INDEX_TIMEOUT_SECONDS
    try:
        result = subprocess.run(
            ["chunkhound", "index", str(repo)],
            cwd=repo,
            check=False,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"ChunkHound index skipped ({error}); keeping FTS-only index", flush=True)
        return
    if result.returncode:
        print("ChunkHound index failed; keeping FTS-only index", flush=True)


def build(repo: Path, database: Path) -> None:
    database.parent.mkdir(parents=True, exist_ok=True)
    if database.exists():
        database.unlink()
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=NORMAL;
        CREATE TABLE documents (
            path TEXT PRIMARY KEY,
            content TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE documents_fts USING fts5(
            path UNINDEXED,
            content,
            tokenize = 'unicode61 tokenchars _'
        );
        """
    )
    count = 0
    for rel in tracked_files(repo):
        path = repo / rel
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel_text = rel.as_posix()
        connection.execute("INSERT INTO documents(path, content) VALUES (?, ?)", (rel_text, content))
        connection.execute("INSERT INTO documents_fts(path, content) VALUES (?, ?)", (rel_text, content))
        count += 1
        if count % 500 == 0:
            connection.commit()
            print(f"indexed {count} files", flush=True)
    connection.commit()
    connection.execute("INSERT INTO documents_fts(documents_fts) VALUES ('optimize')")
    connection.close()
    print(f"indexed {count} files -> {database}")
    maybe_index_chunkhound(repo)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    build(args.repo.resolve(), args.database.resolve())


if __name__ == "__main__":
    main()
