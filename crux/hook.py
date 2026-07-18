#!/usr/bin/env python3
"""Compatible PreToolUse hook adapter for Codex and Claude Code."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from crux.enrich import format_evidence, search


def tool_text(tool_input: dict) -> str:
    values: list[str] = []
    for key in ("pattern", "query", "command", "cmd", "file_path", "path", "glob"):
        value = tool_input.get(key)
        if isinstance(value, str):
            values.append(value)
    return " ".join(values)


def append_trace(record: dict) -> None:
    target = os.environ.get("CRUX_HOOK_TRACE")
    if not target:
        return
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        print("{}")
        return

    tool_name = str(payload.get("tool_name", ""))
    tool_input = payload.get("tool_input") or {}
    text = tool_text(tool_input)
    database_value = os.environ.get("CRUX_INDEX")
    context = ""
    items = []
    if database_value and text:
        items = search(Path(database_value), text)
        context = format_evidence(items, text)

    append_trace(
        {
            "timestamp": time.time(),
            "event": payload.get("hook_event_name", "PreToolUse"),
            "session_id": payload.get("session_id"),
            "tool_name": tool_name,
            "tool_input": tool_input,
            "intent_proxy": text,
            "evidence": [item.__dict__ for item in items],
            "context": context,
        }
    )

    if not context:
        print("{}")
        return
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": context,
                }
            }
        )
    )


if __name__ == "__main__":
    main()

