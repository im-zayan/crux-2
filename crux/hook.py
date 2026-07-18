#!/usr/bin/env python3
"""Compatible PreToolUse hook adapter for Codex and Claude Code."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from crux.enrich import (
    RetrievalOutcome,
    classify_pattern,
    format_evidence,
    grep_intent,
    grep_scope,
    retrieval_mode,
    retrieve,
)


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
    event = str(payload.get("hook_event_name", "PreToolUse"))
    text = grep_intent(tool_name, tool_input)
    classification = classify_pattern(text) if text else ""
    path_scope = grep_scope(tool_name, tool_input) if text else None
    database_value = os.environ.get("CRUX_INDEX")
    context = ""
    items = []
    outcome = RetrievalOutcome([], retrieval_mode(), "not_queried")
    if database_value and text:
        outcome = retrieve(
            Path(database_value),
            text,
            classification=classification,
            path_scope=path_scope,
        )
        items = outcome.evidence
        context = format_evidence(items, text)
        sentinel = os.environ.get("CRUX_CONTEXT_SENTINEL")
        if context and sentinel:
            context = f"{context}\nHook sentinel: {sentinel}"
    evidence_injected = bool(context)

    append_trace(
        {
            "timestamp": time.time(),
            "event": event,
            "session_id": payload.get("session_id"),
            "tool_use_id": payload.get("tool_use_id"),
            "tool_name": tool_name,
            "tool_input": tool_input,
            "intent_proxy": text or "",
            "intent_classification": classification,
            "path_scope": path_scope,
            "evidence": [item.__dict__ for item in items],
            "retrieval_sources": sorted({item.source for item in items}),
            "retrieval_mode": outcome.mode,
            "retrieval_status": outcome.status,
            "evidence_injected": evidence_injected,
            "tool_replaced": False,
            "context": context,
        }
    )

    if not context:
        print("{}")
        return
    hook_output = {
        "hookEventName": "PreToolUse",
        "additionalContext": context,
    }
    print(json.dumps({"hookSpecificOutput": hook_output}))


if __name__ == "__main__":
    main()
