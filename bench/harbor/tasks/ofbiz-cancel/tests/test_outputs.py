"""Evidence-shape verifier: it checks resolvable citations, not correctness."""

from __future__ import annotations

from pathlib import Path

from citation_check import supported_citations


answer = Path("/app/answer.md")
assert answer.is_file(), "agent did not write /app/answer.md"
text = answer.read_text(encoding="utf-8")
assert text.strip(), "answer.md is empty"

# Agents emit ``path:line``, ``File: path / Lines N-M``, shortened paths, and
# basenames. Resolve those forms against the checkout rather than rewarding one
# renderer's punctuation. This still does not establish that a cited line
# supports the prose; independent semantic scoring remains separate.
citations = supported_citations(text, Path("/app"))
assert len({path for path, _line in citations}) >= 3, (
    "answer needs at least three resolvable OFBiz Java/XML/Groovy citations"
)
