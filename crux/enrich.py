"""Query-conditioned evidence retrieval used by every harness adapter."""

from __future__ import annotations

import json
import os
import re
import shlex
import sqlite3
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


WORD = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,}")
REGEX_META = re.compile(r"[\\^$*+?{}()|[\]]")
CODE_KEYWORDS = re.compile(
    r"\b(function|class|import|export|interface|type|const|def|async)\b", re.IGNORECASE
)
CODE_TOKENS = re.compile(r"[A-Z][a-z]|[a-z][A-Z]|_[a-z]|\.\w|\(|::")
QUESTION_WORDS = re.compile(r"\b(how|where|what|why|when|trace|map|explain)\b", re.IGNORECASE)
ARCH_WORDS = re.compile(r"\b(end to end|pipeline|flow|architecture|data flow|system)\b", re.IGNORECASE)
PIPE_LITERAL = re.compile(r"^[^\\^$*+?{}\[\]()]+$")
STOP = {
    "and", "are", "bash", "cat", "command", "file", "find", "for", "from", "grep",
    "head", "into", "line", "lines", "path", "read", "repo", "sed", "tail", "that",
    "the", "this", "tool", "use", "what", "when", "where", "with",
}
CHUNKHOUND_TIMEOUT_SECONDS = 5
CHUNKHOUND_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
CHUNKHOUND_PATH = re.compile(r"\[\d+\]\s+(.+)$")
CHUNKHOUND_SCORE = re.compile(r"(?:Score|Similarity):\s*([\d.]+)")
CHUNKHOUND_LINES = re.compile(r"Lines\s+(\d+)(?:-\d+)?$")
SEMANTIC_MIN_SCORE = 0.45
RETRIEVAL_LIMIT = 5
SECRET_VALUE = re.compile(
    r"(?i)\b(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*[^\s,;]+"
)
BEARER_TOKEN = re.compile(r"(?i)\bAuthorization\s*:\s*Bearer\s+\S+")
HOST_PATH = re.compile(r"/(?:Users|home|private|tmp)/[^\s'\"`]+")
SHELL_BREAKS = {";", "&&", "||", "|"}
GREP_OPTIONS_WITH_VALUES = {
    "-A", "-B", "-C", "-D", "-d", "-f", "-g", "-m", "-t", "-T",
    "--after-context", "--before-context", "--context", "--encoding", "--file",
    "--glob", "--iglob", "--max-count", "--max-depth", "--sort", "--sortr",
    "--threads", "--type", "--type-add", "--type-clear",
}


@dataclass(frozen=True)
class Evidence:
    path: str
    line: int
    snippet: str
    score: float
    source: str = "fts"


@dataclass(frozen=True)
class RetrievalOutcome:
    evidence: list[Evidence]
    mode: str
    status: str


class ChunkHoundQueryTimeout(RuntimeError):
    pass


def query_terms(text: str) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    for match in WORD.findall(text):
        term = match.lower()
        if term in STOP or len(term) < 4 or term in seen:
            continue
        seen.add(term)
        terms.append(term)
    return terms[:12]


def _pattern_after_grep(words: list[str], start: int) -> str | None:
    """Extract a grep pattern conservatively without interpreting the shell."""
    index = start
    while index < len(words) and words[index] not in SHELL_BREAKS:
        word = words[index]
        if word == "--":
            return words[index + 1] if index + 1 < len(words) else None
        if word in {"-e", "--regexp"}:
            return words[index + 1] if index + 1 < len(words) else None
        if word.startswith("-e") and len(word) > 2:
            return word[2:]
        if word.startswith("--regexp="):
            return word.split("=", 1)[1]
        if word in GREP_OPTIONS_WITH_VALUES:
            index += 2
            continue
        if word.startswith("--") or (word.startswith("-") and word != "-"):
            index += 1
            continue
        return word
    return None


def grep_intent(tool_name: str, tool_input: dict) -> str | None:
    """Treat the agent's grep pattern—not its whole command—as revealed intent."""
    normalized_tool = tool_name.lower()
    if normalized_tool == "grep":
        pattern = tool_input.get("pattern")
        return pattern.strip() if isinstance(pattern, str) and pattern.strip() else None
    if normalized_tool not in {"bash", "shell", "exec_command"}:
        return None
    command = tool_input.get("command") or tool_input.get("cmd")
    if not isinstance(command, str) or not command.strip():
        return None
    try:
        words = shlex.split(command, posix=True)
    except ValueError:
        return None
    for index, word in enumerate(words):
        executable = Path(word).name
        if executable in {"rg", "grep"}:
            pattern = _pattern_after_grep(words, index + 1)
            return pattern.strip() if pattern and pattern.strip() else None
        if executable == "git" and index + 1 < len(words) and words[index + 1] == "grep":
            pattern = _pattern_after_grep(words, index + 2)
            return pattern.strip() if pattern and pattern.strip() else None
    return None


def classify_pattern(pattern: str) -> str:
    """Recover OG's cheap literal/structural/semantic/complex routing signal."""
    keyword = CODE_KEYWORDS.search(pattern)
    if keyword:
        words = pattern.strip().split()
        if all(CODE_KEYWORDS.match(word) for word in words) or CODE_TOKENS.search(
            pattern
        ) or REGEX_META.search(pattern):
            return "structural"
    words = pattern.split()
    has_regex = bool(REGEX_META.search(pattern))
    if len(words) >= 6 and not has_regex:
        return "complex"
    if 3 <= len(words) <= 5 and not has_regex:
        return "semantic"
    return "literal"


def normalize_semantic_query(pattern: str) -> str:
    """Turn agent-style `foo|bar|baz` literal alternations into vector-friendly text."""
    if "|" not in pattern:
        return pattern
    without_pipes = pattern.replace("|", "")
    terms = [term.strip() for term in pattern.split("|") if term.strip()]
    if terms and PIPE_LITERAL.fullmatch(without_pipes):
        return " ".join(dict.fromkeys(terms))
    return pattern


def grep_scope(tool_name: str, tool_input: dict) -> str | None:
    """Derive a safe repository-relative scope from a native grep boundary."""
    if tool_name.lower() != "grep":
        return None
    value = tool_input.get("path") or tool_input.get("directory")
    if not isinstance(value, str) or not value.strip() or value == ".":
        return None
    candidate = Path(value)
    cwd_value = tool_input.get("_crux_cwd")
    if candidate.is_absolute():
        if not isinstance(cwd_value, str):
            return None
        try:
            candidate = candidate.resolve().relative_to(Path(cwd_value).resolve())
        except (OSError, ValueError):
            return None
    if not candidate.parts or any(part in {"", ".", ".."} for part in candidate.parts):
        return None
    scope = candidate.as_posix()
    return scope[:500]


def _line_for(content: str, terms: list[str]) -> tuple[int, str]:
    lowered = [term.lower() for term in terms]
    lines = content.splitlines()
    best_index = 0
    best_score = -1
    for index, line in enumerate(lines):
        candidate = line.lower()
        score = sum(term in candidate for term in lowered)
        if score > best_score:
            best_score = score
            best_index = index
    start = max(0, best_index - 1)
    end = min(len(lines), best_index + 2)
    snippet = " ".join(part.strip() for part in lines[start:end] if part.strip())
    return best_index + 1, snippet[:360]


def _lexical_search(database: Path, text: str, limit: int) -> list[Evidence]:
    terms = query_terms(text)
    if not terms or not database.exists():
        return []
    expression = " OR ".join(f'"{term}"*' for term in terms)
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            """
            SELECT path, content, bm25(documents_fts, 2.4, 1.0) AS rank
            FROM documents_fts
            WHERE documents_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (expression, limit * 4),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        connection.close()

    evidence: list[Evidence] = []
    seen_families: dict[str, int] = {}
    for path, content, rank in rows:
        family = str(Path(path).parent)
        if seen_families.get(family, 0) >= 2:
            continue
        line, snippet = _line_for(content, terms)
        if not snippet:
            continue
        evidence.append(Evidence(path=path, line=line, snippet=snippet, score=float(-rank)))
        seen_families[family] = seen_families.get(family, 0) + 1
        if len(evidence) >= limit:
            break
    return evidence


def validate_chunkhound_root(root: Path, expected_revision: str) -> bool:
    """Verify that a clean checkout and its prepared index name the same revision."""
    config_path = root / ".chunkhound.json"
    revision_marker = root / ".chunkhound" / "crux-index-revision"
    if not root.is_dir() or not config_path.is_file() or not revision_marker.is_file():
        return False
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        embedding = config["embedding"]
        provider = embedding["provider"].strip().lower()
    except (KeyError, OSError, TypeError, ValueError):
        return False
    if provider == "openai":
        base_url = embedding.get("base_url")
        hostname = urlparse(base_url).hostname if isinstance(base_url, str) else None
        if not hostname or hostname.lower() not in CHUNKHOUND_LOCAL_HOSTS:
            return False
    elif provider != "voyageai":
        return False
    try:
        revision = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True, timeout=2
        ).strip()
        changed = subprocess.check_output(
            ["git", "-C", str(root), "status", "--porcelain"], text=True, timeout=2
        ).splitlines()
    except (OSError, subprocess.SubprocessError):
        return False
    allowed_generated_files = {
        "?? .chunkhound.json",
        "?? .chunkhound/",
        "?? .crux/",
        "?? .opencode/",
    }
    try:
        indexed_revision = revision_marker.read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return not (
        revision != expected_revision
        or indexed_revision != expected_revision
        or any(line not in allowed_generated_files for line in changed)
    )


def sanitize_evidence(item: Evidence, root: Path | None = None) -> Evidence | None:
    """Bound bridge output and remove host paths or credential-shaped values."""
    candidate = Path(item.path)
    if candidate.is_absolute():
        if root is None:
            return None
        try:
            candidate = candidate.resolve().relative_to(root.resolve())
        except (OSError, ValueError):
            return None
    if not candidate.parts or any(part in {"", ".", ".."} for part in candidate.parts):
        return None
    path = candidate.as_posix()
    if path.startswith(".chunkhound/") or "\x00" in path:
        return None
    snippet = " ".join(item.snippet.split())
    snippet = SECRET_VALUE.sub(lambda match: f"{match.group(1)}=[redacted]", snippet)
    snippet = BEARER_TOKEN.sub("Authorization: Bearer [redacted]", snippet)
    snippet = HOST_PATH.sub("[local-path]", snippet)[:360]
    if not snippet:
        return None
    return Evidence(
        path=path[:300],
        line=max(1, min(int(item.line), 10_000_000)),
        snippet=snippet,
        score=max(-1_000_000.0, min(float(item.score), 1_000_000.0)),
        source=item.source,
    )


def _chunkhound_cli_search(
    root: Path,
    text: str,
    limit: int,
    *,
    timeout: float = CHUNKHOUND_TIMEOUT_SECONDS,
    path_filter: str | None = None,
    search_mode: str = "single-hop",
) -> list[Evidence]:
    """Query the installed ChunkHound CLI against an already verified index."""
    try:
        command = [
            "chunkhound",
            "search",
            f"--{search_mode}",
            text,
            str(root),
            "--page-size",
            str(limit),
        ]
        if path_filter:
            command.extend(["--path-filter", path_filter])
        completed = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            check=False,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise ChunkHoundQueryTimeout from error
    except OSError:
        return []
    if completed.returncode:
        return []

    evidence: list[Evidence] = []
    path: str | None = None
    line = 1
    score = 0.0
    content: list[str] = []
    in_fence = False

    def append_current() -> None:
        if path and content:
            sanitized = sanitize_evidence(
                Evidence(
                    path=path,
                    line=line,
                    snippet=" ".join(content),
                    score=score,
                    source="chunkhound-local",
                ),
                root,
            )
            if sanitized:
                evidence.append(sanitized)

    for raw_line in completed.stdout.splitlines():
        item = raw_line.strip()
        match = CHUNKHOUND_PATH.search(item)
        if match:
            append_current()
            candidate = Path(match.group(1))
            path = candidate.as_posix()
            line, score, content, in_fence = 1, 0.0, [], False
            continue
        if path is None:
            continue
        score_match = CHUNKHOUND_SCORE.search(item)
        if score_match:
            score = float(score_match.group(1))
            continue
        line_match = CHUNKHOUND_LINES.search(item)
        if line_match:
            line = int(line_match.group(1))
            continue
        if item == "```":
            in_fence = not in_fence
            continue
        if in_fence and item:
            content.append(item)
    append_current()
    return evidence[:limit]


def _bridge_url() -> str | None:
    value = os.environ.get("CRUX_CHUNKHOUND_BRIDGE_URL")
    if not value:
        return None
    parsed = urlparse(value)
    if (
        parsed.scheme != "http"
        or not parsed.hostname
        or parsed.hostname.lower() not in CHUNKHOUND_LOCAL_HOSTS
        or parsed.username
        or parsed.password
    ):
        return None
    return value


def _bridge_timeout() -> float | None:
    value = os.environ.get("CRUX_CHUNKHOUND_TIMEOUT_SECONDS")
    if not value:
        return None
    try:
        timeout = float(value)
    except ValueError:
        return None
    return timeout if 0.1 <= timeout <= 60.0 else None


def _semantic_bridge_search(
    text: str, limit: int, *, path_scope: str | None = None
) -> RetrievalOutcome:
    url = _bridge_url()
    revision = os.environ.get("CRUX_CHUNKHOUND_REVISION")
    timeout = _bridge_timeout()
    if not url or not revision or timeout is None:
        return RetrievalOutcome([], "semantic", "semantic_error")
    search_mode = os.environ.get("CRUX_SEMANTIC_HOPS", "single-hop").strip().lower()
    if search_mode not in {"single-hop", "multi-hop"}:
        return RetrievalOutcome([], "semantic", "semantic_error")
    body = json.dumps(
        {
            "intent": normalize_semantic_query(text)[:2_000],
            "expected_revision": revision,
            "limit": limit,
            "path_scope": path_scope,
            "search_mode": search_mode,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(32_000))
    except TimeoutError:
        return RetrievalOutcome([], "semantic", "semantic_timeout")
    except urllib.error.HTTPError as error:
        return RetrievalOutcome(
            [], "semantic", "semantic_timeout" if error.code == 504 else "semantic_error"
        )
    except (OSError, ValueError, urllib.error.URLError):
        return RetrievalOutcome([], "semantic", "semantic_error")
    results = payload.get("evidence") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        return RetrievalOutcome([], "semantic", "semantic_error")
    evidence: list[Evidence] = []
    seen_paths: set[str] = set()
    for raw in results[:limit]:
        if not isinstance(raw, dict):
            continue
        try:
            item = Evidence(
                path=str(raw["path"]),
                line=int(raw["line"]),
                snippet=str(raw["snippet"]),
                score=float(raw["score"]),
                source="chunkhound-host",
            )
        except (KeyError, TypeError, ValueError):
            continue
        sanitized = sanitize_evidence(item)
        if (
            sanitized
            and sanitized.score >= SEMANTIC_MIN_SCORE
            and sanitized.path not in seen_paths
        ):
            evidence.append(sanitized)
            seen_paths.add(sanitized.path)
    status = "ok" if evidence else "semantic_empty"
    return RetrievalOutcome(evidence, "semantic", status)


def retrieval_mode() -> str:
    value = os.environ.get("CRUX_RETRIEVAL_MODE", "fts").strip().lower()
    return value if value in {"fts", "semantic", "adaptive"} else "invalid"


def retrieve(
    database: Path,
    text: str,
    limit: int = RETRIEVAL_LIMIT,
    *,
    classification: str | None = None,
    path_scope: str | None = None,
) -> RetrievalOutcome:
    """Run exactly one declared retrieval condition; never cross-fallback."""
    mode = retrieval_mode()
    if mode == "fts":
        return RetrievalOutcome(_lexical_search(database, text, limit), "fts", "ok")
    if mode == "semantic":
        return _semantic_bridge_search(text, limit, path_scope=path_scope)
    if mode == "adaptive":
        tier = classification or classify_pattern(text)
        if tier in {"semantic", "complex"}:
            return _semantic_bridge_search(text, limit, path_scope=path_scope)
        return RetrievalOutcome(_lexical_search(database, text, limit), "fts", "ok")
    return RetrievalOutcome([], mode, "retrieval_config_error")


def search(database: Path, text: str, limit: int = RETRIEVAL_LIMIT) -> list[Evidence]:
    """Compatibility wrapper returning evidence from the declared condition."""
    return retrieve(database, text, limit).evidence


def format_evidence(items: list[Evidence], intent: str) -> str:
    if not items:
        return ""
    lines = [
        f"Search results for: {intent[:180]}",
        "Potentially relevant regions (verify before claiming):",
    ]
    for item in items:
        lines.append(f"- {item.path}:{item.line} | {item.snippet}")
    lines.append("These are compact leads, including possible contradictions; verify them in the repository.")
    return "\n".join(lines)
