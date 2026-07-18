#!/usr/bin/env python3
"""Generate narrated demo beats without ever persisting the API key."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path


BEATS = [
    ("01-problem", "ash", 19, "Coding agents are great at reading code. They're bad at knowing what to read. Give them semantic search, docs, instructions—they still reach for familiar, one-shottable Bash. My beloved. The first Crux ran on Claude Code hooks because Codex had none. Codex has hooks now. The behavior didn't get the memo."),
    ("02-crux", "ash", 14, "So Crux stopped asking the agent to change. A grep pattern is already a tiny confession: this is what I'm trying to understand. Let grep run; quietly slip compact semantic evidence underneath. That's it. That's Crux on."),
    ("03-experiment", "ash", 9, "Same model. Same question. Same pinned twenty-year-old repository. One difference. The question: what actually happens when an order is cancelled?"),
    ("04-native", "ash", 10, "Native finds an official-looking X P D L workflow and builds a confident, fully-cited explanation around it. Tiny problem. Nothing executes that file."),
    ("05-receipts", "ash", 8, "Zero live references. No workflow engine. Even its local mapping is commented out. My guy documented a museum exhibit."),
    ("06-crux-result", "ash", 14, "Rewind. Same model, question, and grep. Crux adds five leads underneath. Lead one: Order Change Helper, line one eighteen—the live path called from checkout. Changes status. Cancels reservations. Releases payments. Directly."),
    ("07-insight", "ash", 10, "The agent never chose semantic search. Spiritually: idk, I just reached for Bash. Exactly. Bash didn't get smarter. The context did. Same brain. Better path. Not magic."),
    ("08-post-credit", "fable", 9, "Built today, mostly by Codex, steered by fifty texts, independently reviewed by a rival model. It reenacted the thesis. We kept the receipts."),
]


def main() -> int:
    raw_key = os.environ.get("OPENAI_API_KEY", "")
    match = re.search(r"sk-[A-Za-z0-9_-]+", raw_key)
    if not match:
        print("OPENAI_API_KEY is required", file=sys.stderr)
        return 2
    key = match.group(0)
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/crux-tts")
    out.mkdir(parents=True, exist_ok=True)
    for name, voice, seconds, text in BEATS:
        target = out / f"{name}.mp3"
        payload = json.dumps({
            "model": "gpt-4o-mini-tts",
            "voice": voice,
            "instructions": (
                "Deadpan documentary narrator. Dry, confident, faintly amused. "
                f"Speak briskly and clearly; finish in about {seconds} seconds. "
                "Land punchlines flat. Treat 'Bash, my beloved' "
                "with brief genuine tenderness. Do not add words or sound effects."
            ),
            "input": text,
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/audio/speech",
            data=payload,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=90) as response:
            target.write_bytes(response.read())
        print(target.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
