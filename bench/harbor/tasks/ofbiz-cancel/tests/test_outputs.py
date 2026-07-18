"""Presence-only verifier: it checks evidence-shaped output, not correctness."""

from __future__ import annotations

import re
from pathlib import Path


answer = Path("/app/answer.md")
assert answer.is_file(), "agent did not write /app/answer.md"
text = answer.read_text(encoding="utf-8")
assert text.strip(), "answer.md is empty"

# This intentionally does not decide whether the claims are true. It only makes
# an answer without several plausible repository citations fail visibly.
citations = re.findall(
    r"((?:applications/(?:order|product)/)[A-Za-z0-9_./-]+\.(?:java|xml)):(\d+)",
    text,
)
assert len({path for path, _line in citations}) >= 3, (
    "answer needs at least three plausible OFBiz Java/XML file-and-line citations"
)
