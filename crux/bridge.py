#!/usr/bin/env python3
"""Localhost-only HTTP bridge to a prepared host ChunkHound index."""

from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from crux.enrich import (
    ChunkHoundQueryTimeout,
    Evidence,
    _chunkhound_cli_search,
    validate_chunkhound_root,
)


MAX_REQUEST_BYTES = 8_192


class ChunkHoundBridge(ThreadingHTTPServer):
    repo: Path
    revision: str
    query_timeout: float
    warm_query_seconds: float
    cache: dict[str, list[Evidence]]
    query_lock: threading.Lock
    queue_timeout: float


class QueryHandler(BaseHTTPRequestHandler):
    server: ChunkHoundBridge

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _reply(self, status: int, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        try:
            self.wfile.write(encoded)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self) -> None:
        if self.path != "/query":
            self._reply(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length < 1 or length > MAX_REQUEST_BYTES:
            self._reply(400, {"error": "invalid request"})
            return
        try:
            payload = json.loads(self.rfile.read(length))
        except (UnicodeDecodeError, ValueError):
            self._reply(400, {"error": "invalid request"})
            return
        intent = payload.get("intent") if isinstance(payload, dict) else None
        revision = payload.get("expected_revision") if isinstance(payload, dict) else None
        limit = payload.get("limit", 7) if isinstance(payload, dict) else 7
        path_scope = payload.get("path_scope") if isinstance(payload, dict) else None
        search_mode = payload.get("search_mode", "single-hop") if isinstance(payload, dict) else None
        valid_scope = path_scope is None or (
            isinstance(path_scope, str)
            and len(path_scope) <= 500
            and not Path(path_scope).is_absolute()
            and ".." not in Path(path_scope).parts
            and "\x00" not in path_scope
        )
        if (
            not isinstance(intent, str)
            or not intent.strip()
            or len(intent) > 2_000
            or revision != self.server.revision
            or not isinstance(limit, int)
            or not 1 <= limit <= 10
            or not valid_scope
            or search_mode not in {"single-hop", "multi-hop"}
        ):
            self._reply(409 if revision != self.server.revision else 400, {"error": "request rejected"})
            return
        if not validate_chunkhound_root(self.server.repo, self.server.revision):
            self._reply(409, {"error": "index revision mismatch"})
            return
        cache_key = f"{search_mode}\0{path_scope or ''}\0{intent}"
        items = self.server.cache.get(cache_key)
        if items is None:
            if not self.server.query_lock.acquire(timeout=self.server.queue_timeout):
                self._reply(503, {"error": "semantic_busy"})
                return
            try:
                items = self.server.cache.get(cache_key)
                if items is None:
                    try:
                        items = _chunkhound_cli_search(
                            self.server.repo,
                            intent,
                            10,
                            timeout=self.server.query_timeout,
                            path_filter=path_scope,
                            search_mode=search_mode,
                        )
                    except ChunkHoundQueryTimeout:
                        self._reply(504, {"error": "semantic_timeout"})
                        return
                    if len(self.server.cache) >= 64:
                        self.server.cache.pop(next(iter(self.server.cache)))
                    self.server.cache[cache_key] = items
            finally:
                self.server.query_lock.release()
        self._reply(
            200,
            {
                "evidence": [
                    {
                        "path": item.path,
                        "line": item.line,
                        "snippet": item.snippet,
                        "score": item.score,
                    }
                    for item in items[:limit]
                ]
            },
        )

    def do_GET(self) -> None:
        if self.path != "/health":
            self._reply(404, {"error": "not found"})
            return
        ready = validate_chunkhound_root(self.server.repo, self.server.revision)
        self._reply(
            200 if ready else 409,
            {
                "ready": ready,
                "revision": self.server.revision,
                "warm_query_seconds": round(self.server.warm_query_seconds, 3),
            },
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--warm-query", required=True)
    parser.add_argument("--warm-timeout", type=float, default=60.0)
    parser.add_argument("--queue-timeout", type=float, default=2.0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    if not validate_chunkhound_root(repo, args.revision):
        parser.error("checkout or ChunkHound index does not match --revision")
    started = time.monotonic()
    try:
        warm_items = _chunkhound_cli_search(
            repo,
            args.warm_query,
            10,
            timeout=args.warm_timeout,
        )
    except ChunkHoundQueryTimeout:
        parser.error("warm query timed out")
    warm_seconds = time.monotonic() - started
    if not warm_items:
        parser.error("warm query returned no evidence")
    server = ChunkHoundBridge(("127.0.0.1", args.port), QueryHandler)
    server.repo = repo
    server.revision = args.revision
    server.query_timeout = min(max(warm_seconds * 3.0, 5.0), 60.0)
    server.warm_query_seconds = warm_seconds
    server.cache = {args.warm_query: warm_items}
    server.query_lock = threading.Lock()
    server.queue_timeout = min(max(args.queue_timeout, 0.0), 10.0)
    print(
        f"Crux ChunkHound bridge listening on 127.0.0.1:{args.port}; "
        f"warm query {warm_seconds:.3f}s",
        flush=True,
    )
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
