"""Resolve common agent citation styles against the checked-out repository."""

from __future__ import annotations

import re
from pathlib import Path


SOURCE_SUFFIXES = (".java", ".xml", ".groovy")
CITATION = re.compile(
    r"(?P<path>(?:applications/)?(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:java|xml|groovy))"
    r"(?:`|\*\*)?\s*(?::|(?:,?\s+lines?\s+))\s*(?P<line>\d+)",
    re.IGNORECASE,
)


def _resolve_path(root: Path, raw_path: str) -> Path | None:
    normalized = raw_path.lstrip("/")
    direct = root / normalized
    if direct.is_file():
        return direct

    # Agents commonly omit the leading ``applications/`` or cite a basename.
    suffix = Path(normalized).as_posix()
    candidates = [
        path
        for path in root.rglob(Path(normalized).name)
        if path.is_file()
        and path.suffix in SOURCE_SUFFIXES
        and ("/" not in suffix or path.as_posix().endswith(suffix))
    ]
    return candidates[0] if len(candidates) == 1 else None


def supported_citations(text: str, root: Path) -> set[tuple[str, int]]:
    """Return citations whose file and first line actually exist."""
    supported: set[tuple[str, int]] = set()
    for match in CITATION.finditer(text):
        path = _resolve_path(root, match.group("path"))
        if path is None:
            continue
        line = int(match.group("line"))
        if line < 1:
            continue
        line_count = len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
        if line <= line_count:
            supported.add((path.relative_to(root).as_posix(), line))
    return supported
