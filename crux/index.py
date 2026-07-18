#!/usr/bin/env python3
"""Build a compact SQLite FTS index for codebase evidence retrieval."""

from __future__ import annotations

import argparse
import os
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    build(args.repo.resolve(), args.database.resolve())


if __name__ == "__main__":
    main()

