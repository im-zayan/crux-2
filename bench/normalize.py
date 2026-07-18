#!/usr/bin/env python3
"""Turn a raw Crux run or Harbor trial into a small replay bundle.

The browser never reads a live checkout, native session log, or credential-bearing
configuration.  This module is deliberately conservative: it preserves observable
agent actions and hook insertions, discards reasoning/system prompts, bounds every
string, and leaves semantic scoring to a human-authored ``score.json`` edit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


TRACE_SCHEMA = "crux.trace.v1"
MAX_MESSAGE = 1_400
MAX_FINAL = 12_000
MAX_TOOL_ARGUMENTS = 700
MAX_TOOL_RESULT = 1_400
MAX_EXCERPT = 900
TEXT_EXTENSIONS = r"(?:py|ts|tsx|js|jsx|java|xml|groovy|md|mdx|json|toml|yaml|yml|sql)"
CITATION = re.compile(rf"(?P<path>[A-Za-z0-9_./-]+\.{TEXT_EXTENSIONS}):(?P<line>\d+)")
ABSOLUTE_HOST_PATH = re.compile(r"/(?:Users|home|private|var/folders|tmp)/[^\s'\"`]+")
SENSITIVE_KEY = re.compile(
    r"(?:api[_-]?key|token|authorization|password|passwd|secret|credential|cookie|access[_-]?key|private[_-]?key)",
    re.IGNORECASE,
)
INTERNAL_ENVELOPE_KEY = re.compile(
    r"^(?:session[_-]?id|tool[_-]?use[_-]?id|transcript[_-]?path|hook[_-]?event[_-]?name|permission[_-]?mode)$",
    re.IGNORECASE,
)
SECRET_ASSIGNMENT = re.compile(
    r"\b(?P<name>[A-Za-z0-9_]*(?:API[_-]?KEY|TOKEN|SECRET|PASSWORD|PASSWD|AUTHORIZATION|COOKIE|CREDENTIAL)[A-Za-z0-9_]*)"
    r"\s*=\s*(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s;]+)",
    re.IGNORECASE,
)
SECRET_MAPPING = re.compile(
    r"(?P<prefix>['\"]?[A-Za-z0-9_]*(?:api[_-]?key|token|authorization|password|passwd|secret|credential|cookie|access[_-]?key|private[_-]?key)[A-Za-z0-9_]*['\"]?\s*[:=]\s*)"
    r"(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s,;}]+)",
    re.IGNORECASE,
)
INTERNAL_IDENTIFIER_MAPPING = re.compile(
    r"(?P<prefix>['\"]?(?:session[_-]?id|tool[_-]?use[_-]?id|transcript[_-]?path|hook[_-]?event[_-]?name|permission[_-]?mode)['\"]?\s*[:=]\s*)"
    r"(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s,;}]+)",
    re.IGNORECASE,
)
BEARER_SECRET = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
URL_CREDENTIALS = re.compile(r"(?P<scheme>https?://)[^/@\s:]+:[^/@\s]+@", re.IGNORECASE)
KNOWN_TOKEN = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|gh[oprsu]_[A-Za-z0-9_]{12,}|xox[baprs]-[A-Za-z0-9-]{12,})\b")
PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [^-\r\n]*PRIVATE KEY-----.*?-----END [^-\r\n]*PRIVATE KEY-----",
    re.IGNORECASE | re.DOTALL,
)
ENVELOPE_NAMES = (
    "recommended_plugins",
    "environment_context",
    "permissions instructions",
    "skills_instructions",
    "apps_instructions",
    "plugins_instructions",
    "app-context",
)
ENVELOPE_BLOCK = re.compile(
    r"<(?P<tag>" + "|".join(re.escape(name) for name in ENVELOPE_NAMES) + r")(?:\s[^>]*)?>.*?</(?P=tag)\s*>",
    re.IGNORECASE | re.DOTALL,
)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _read_json_lines(path: Path) -> Iterable[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    records: list[dict[str, Any]] = []
    for line in lines:
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            records.append(value)
    return records


def _parse_time(value: Any) -> datetime | None:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if not isinstance(value, str) or not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        result = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    return result if result.tzinfo else result.replace(tzinfo=timezone.utc)


def _bounded_text(value: Any, limit: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    value = ENVELOPE_BLOCK.sub("", value)
    value = PRIVATE_KEY_BLOCK.sub("<redacted-private-key>", value)
    value = SECRET_ASSIGNMENT.sub(lambda match: f"{match.group('name')}=<redacted>", value)
    value = BEARER_SECRET.sub("Bearer <redacted>", value)
    value = SECRET_MAPPING.sub(lambda match: f"{match.group('prefix')}<redacted>", value)
    value = INTERNAL_IDENTIFIER_MAPPING.sub(lambda match: f"{match.group('prefix')}<redacted>", value)
    value = URL_CREDENTIALS.sub(lambda match: f"{match.group('scheme')}<redacted>@", value)
    value = KNOWN_TOKEN.sub("<redacted-token>", value)
    value = ABSOLUTE_HOST_PATH.sub("<local-path>", value)
    value = value.replace("\x00", "")
    if len(value) <= limit:
        return value
    return value[: max(0, limit - 32)].rstrip() + "\n… [bounded for replay]"


def _public_value(value: Any, *, limit: int) -> Any:
    """Keep the shape of simple arguments while removing host-specific bulk."""
    if isinstance(value, str):
        return _bounded_text(value, limit)
    if isinstance(value, bool) or value is None or isinstance(value, (int, float)):
        return value
    if isinstance(value, list):
        return [_public_value(item, limit=limit) for item in value[:8]]
    if isinstance(value, dict):
        public: dict[str, Any] = {}
        for key, item in list(value.items())[:12]:
            name = str(key)
            if INTERNAL_ENVELOPE_KEY.search(name):
                continue
            public[name] = "<redacted>" if SENSITIVE_KEY.search(name) else _public_value(item, limit=limit)
        return public
    return _bounded_text(value, limit)


def _relative_ms(value: Any, origin: datetime | None, fallback: int) -> int:
    instant = _parse_time(value)
    if origin is None or instant is None:
        return fallback
    return max(0, int((instant - origin).total_seconds() * 1000))


def _duration_ms(result: dict[str, Any]) -> int | None:
    execution = result.get("agent_execution")
    time_source = execution if isinstance(execution, dict) else result
    start = _parse_time(time_source.get("started_at"))
    finish = _parse_time(time_source.get("finished_at"))
    if start is None or finish is None:
        return None
    return max(0, int((finish - start).total_seconds() * 1000))


def _status(result: dict[str, Any]) -> str:
    if not result:
        return "unknown"
    if result.get("exception_info"):
        return "failed"
    exit_code = result.get("exit_code", result.get("exitCode"))
    if isinstance(exit_code, int) and exit_code != 0:
        return "failed"
    if result.get("interruption_reason") or result.get("interrupted") is True:
        return "incomplete"
    if not result.get("finished_at"):
        return "incomplete"
    return "completed"


def _agent_metadata(result: dict[str, Any], config: dict[str, Any]) -> dict[str, str]:
    info = result.get("agent_info") if isinstance(result.get("agent_info"), dict) else {}
    model = info.get("model_info") if isinstance(info.get("model_info"), dict) else {}
    configured_value = config.get("agent")
    configured = configured_value if isinstance(configured_value, dict) else {}
    name = str(info.get("name") or configured.get("name") or configured_value or "unknown")
    return {
        "harness": "harbor" if result else "raw",
        "agent": name,
        "model": str(model.get("name") or configured.get("model_name") or "unknown"),
        "version": str(info.get("version") or configured.get("kwargs", {}).get("version") or "unknown"),
        "condition": "on" if "crux" in name.lower() else "off",
    }


@dataclass
class EventWriter:
    run_id: str
    origin: datetime | None
    events: list[dict[str, Any]]
    latest_at_ms: int = 0
    emission_order: int = 0

    def emit(
        self,
        event_type: str,
        payload: dict[str, Any],
        *,
        at: Any = None,
        source: str,
        raw_ref: str | None = None,
    ) -> None:
        at_ms = _relative_ms(at, self.origin, self.latest_at_ms)
        self.latest_at_ms = max(self.latest_at_ms, at_ms)
        self.emission_order += 1
        item: dict[str, Any] = {
            "schema": TRACE_SCHEMA,
            "runId": self.run_id,
            "atMs": at_ms,
            "type": event_type,
            "source": source,
            "payload": payload,
        }
        if raw_ref:
            item["rawRef"] = raw_ref
        item["_emissionOrder"] = self.emission_order
        self.events.append(item)

    def finalize(self) -> None:
        priority = {
            "run.started": 0,
            "capability.available": 10,
            "prompt.submitted": 20,
            "agent.message": 30,
            "tool.called": 40,
            "crux.intervened": 50,
            "evidence.observed": 60,
            "tool.returned": 70,
            "answer.final": 80,
            "run.finished": 100,
        }
        self.events.sort(
            key=lambda event: (
                event["atMs"],
                priority.get(event["type"], 50),
                event["_emissionOrder"],
            )
        )
        for seq, event in enumerate(self.events, start=1):
            event["seq"] = seq
            event.pop("_emissionOrder", None)


@dataclass
class ToolBoundary:
    call_id: str
    at: Any
    normalized_arguments: str
    matched: bool = False


def _normalized_command(value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    value = re.sub(r"\\+[nrt]", " ", value).replace('\\"', '"')
    # Token normalization makes an exact shell command embedded in a Codex
    # exec wrapper comparable with the command received by PreToolUse.
    return " ".join(re.findall(r"[a-z0-9_./*!?=|&:+-]+", value.lower()))


def _hook_command(record: dict[str, Any]) -> str:
    tool_input = record.get("tool_input") if isinstance(record.get("tool_input"), dict) else {}
    return str(tool_input.get("command") or tool_input.get("cmd") or record.get("intent_proxy") or "")


def _match_boundary(record: dict[str, Any], boundaries: list[ToolBoundary]) -> ToolBoundary | None:
    needle = _normalized_command(_hook_command(record))
    if not needle:
        return None
    available = [boundary for boundary in boundaries if not boundary.matched and boundary.normalized_arguments]
    exact = [boundary for boundary in available if needle == boundary.normalized_arguments]
    if len(exact) == 1:
        exact[0].matched = True
        return exact[0]
    if exact:
        return None
    contained = [
        boundary
        for boundary in available
        if needle in boundary.normalized_arguments or boundary.normalized_arguments in needle
    ]
    if len(contained) == 1:
        contained[0].matched = True
        return contained[0]
    return None


def _extract_citations(writer: EventWriter, text: str, *, at: Any, raw_ref: str) -> None:
    seen: set[tuple[str, str]] = set()
    for match in CITATION.finditer(text):
        pair = (match.group("path"), match.group("line"))
        if pair in seen:
            continue
        seen.add(pair)
        writer.emit(
            "evidence.observed",
            {"path": pair[0], "line": int(pair[1]), "origin": "native"},
            at=at,
            source="native-trajectory",
            raw_ref=raw_ref,
        )


def _public_task_prompt(text: Any) -> str:
    """Remove transport/setup envelopes while retaining adjacent user text."""
    if not isinstance(text, str):
        return ""
    previous = None
    while text != previous:
        previous = text
        text = ENVELOPE_BLOCK.sub("", text)
    return _bounded_text(text.strip(), MAX_MESSAGE)


def _trajectory_task_hash(trajectory: dict[str, Any]) -> str | None:
    steps = trajectory.get("steps") if isinstance(trajectory.get("steps"), list) else []
    prompts = [
        prompt
        for step in steps
        if isinstance(step, dict)
        and step.get("source") == "user"
        and (prompt := _public_task_prompt(step.get("message")))
    ]
    if not prompts:
        return None
    return hashlib.sha256("\n\n".join(prompts).encode("utf-8")).hexdigest()


def _validated_public_task_hash(value: Any) -> str | None:
    """Accept only an explicit SHA-256, never silently reinterpret caller text."""
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", value.strip()):
        raise ValueError("public task hash must be exactly 64 hexadecimal characters")
    return value.strip().lower()


def _explicit_provenance_is_valid(
    *, repository: str | None, repository_pin: str | None, task_label: str | None, public_label: str | None
) -> bool:
    return bool(
        isinstance(repository, str)
        and re.fullmatch(r"https://[^\s]+", repository.strip())
        and isinstance(repository_pin, str)
        and re.fullmatch(r"[0-9a-fA-F]{40}", repository_pin.strip())
        and isinstance(task_label, str)
        and task_label.strip()
        and isinstance(public_label, str)
        and public_label.strip()
    )


def _atif_events(
    writer: EventWriter,
    trajectory: dict[str, Any],
    *,
    final_holder: list[str],
    boundaries: list[ToolBoundary],
) -> None:
    steps = trajectory.get("steps")
    if not isinstance(steps, list):
        return
    for step in steps:
        if not isinstance(step, dict):
            continue
        timestamp = step.get("timestamp")
        raw_ref = f"agent/trajectory.json:step:{step.get('step_id', '?')}"
        source = step.get("source")
        raw_message = step.get("message")
        message = _bounded_text(raw_message, MAX_MESSAGE)
        if source == "user" and (public_prompt := _public_task_prompt(raw_message)):
            writer.emit(
                "prompt.submitted",
                {"text": public_prompt},
                at=timestamp,
                source="native-trajectory",
                raw_ref=raw_ref,
            )
        elif source == "agent" and message:
            writer.emit(
                "agent.message",
                {"text": message},
                at=timestamp,
                source="native-trajectory",
                raw_ref=raw_ref,
            )
            _extract_citations(writer, message, at=timestamp, raw_ref=raw_ref)
            final_holder[:] = [_bounded_text(raw_message, MAX_FINAL)]

        details = step.get("extra") if isinstance(step.get("extra"), dict) else {}
        call_details = details.get("tool_call_details") if isinstance(details.get("tool_call_details"), dict) else {}
        calls = step.get("tool_calls")
        if not isinstance(calls, list):
            continue
        observations = step.get("observation") if isinstance(step.get("observation"), dict) else {}
        results = observations.get("results") if isinstance(observations.get("results"), list) else []
        output_for_call = {
            str(item.get("source_call_id")): item.get("content")
            for item in results
            if isinstance(item, dict) and item.get("source_call_id") is not None
        }
        for index, call in enumerate(calls):
            if not isinstance(call, dict):
                continue
            call_id = str(call.get("tool_call_id") or f"{step.get('step_id', 'step')}-{index}")
            tool_name = str(call.get("function_name") or "unknown")
            raw_arguments = call.get("arguments") or {}
            boundaries.append(ToolBoundary(call_id, timestamp, _normalized_command(raw_arguments)))
            writer.emit(
                "tool.called",
                {
                    "tool": tool_name,
                    "arguments": _public_value(raw_arguments, limit=MAX_TOOL_ARGUMENTS),
                    "callId": call_id,
                },
                at=timestamp,
                source="native-trajectory",
                raw_ref=raw_ref,
            )
            detail = call_details.get(call_id) if isinstance(call_details.get(call_id), dict) else {}
            output = output_for_call.get(call_id)
            if output is not None or detail:
                writer.emit(
                    "tool.returned",
                    {
                        "tool": tool_name,
                        "callId": call_id,
                        "status": str(detail.get("status") or "completed"),
                        "summary": _bounded_text(output, MAX_TOOL_RESULT),
                    },
                    at=timestamp,
                    source="native-trajectory",
                    raw_ref=raw_ref,
                )


def _raw_stream_events(
    writer: EventWriter,
    stdout_path: Path,
    *,
    final_holder: list[str],
    boundaries: list[ToolBoundary],
) -> None:
    """Best-effort support for Codex/Claude JSON streams in the raw-run contract."""
    for line_number, record in enumerate(_read_json_lines(stdout_path), start=1):
        raw_ref = f"stdout.jsonl:{line_number}"
        event_type = str(record.get("type") or "")
        item = record.get("item") if isinstance(record.get("item"), dict) else record
        item_type = str(item.get("type") or event_type)
        timestamp = record.get("timestamp") or item.get("timestamp")
        if item_type in {"agent_message", "assistant"}:
            content = item.get("text") or item.get("content") or record.get("message")
            text = _bounded_text(content, MAX_MESSAGE)
            if text:
                writer.emit("agent.message", {"text": text}, at=timestamp, source="raw-stream", raw_ref=raw_ref)
                _extract_citations(writer, text, at=timestamp, raw_ref=raw_ref)
                final_holder[:] = [_bounded_text(content, MAX_FINAL)]
        elif item_type in {"command_execution", "tool_use", "function_call"}:
            call_id = str(item.get("call_id") or item.get("id") or line_number)
            tool = str(item.get("name") or item.get("tool_name") or "exec")
            arguments = item.get("arguments") or {"command": item.get("command")}
            boundaries.append(ToolBoundary(call_id, timestamp, _normalized_command(arguments)))
            writer.emit(
                "tool.called",
                {"tool": tool, "arguments": _public_value(arguments, limit=MAX_TOOL_ARGUMENTS), "callId": call_id},
                at=timestamp,
                source="raw-stream",
                raw_ref=raw_ref,
            )
            result = item.get("output") or item.get("aggregated_output") or item.get("result")
            if result is not None:
                writer.emit(
                    "tool.returned",
                    {"tool": tool, "callId": call_id, "status": str(item.get("status") or "completed"), "summary": _bounded_text(result, MAX_TOOL_RESULT)},
                    at=timestamp,
                    source="raw-stream",
                    raw_ref=raw_ref,
                )


def _hook_events(
    writer: EventWriter,
    hook_path: Path,
    excerpts_dir: Path,
    *,
    boundaries: list[ToolBoundary],
) -> list[str]:
    anomalies: list[str] = []
    for line_number, record in enumerate(_read_json_lines(hook_path), start=1):
        boundary = _match_boundary(record, boundaries)
        retrieval_mode = _bounded_text(record.get("retrieval_mode"), 40)
        retrieval_status = _bounded_text(record.get("retrieval_status"), 80)
        retrieval_sources = [
            _bounded_text(item, 80)
            for item in record.get("retrieval_sources", [])
            if isinstance(item, str)
        ][:7]
        if retrieval_status in {"semantic_timeout", "semantic_error", "retrieval_config_error"}:
            anomalies.append(retrieval_status)
        if retrieval_status and retrieval_status != "not_queried":
            writer.emit(
                "crux.retrieval",
                {
                    "callId": boundary.call_id if boundary else None,
                    "mode": retrieval_mode,
                    "status": retrieval_status,
                    "sources": retrieval_sources,
                    "evidenceInjected": record.get("evidence_injected") is True,
                    "toolReplaced": False,
                },
                at=boundary.at if boundary else record.get("timestamp"),
                source="crux-hook",
                raw_ref=f"hooks.jsonl:{line_number}",
            )
        evidence = record.get("evidence") if isinstance(record.get("evidence"), list) else []
        leads: list[dict[str, Any]] = []
        for item in evidence[:7]:
            if not isinstance(item, dict):
                continue
            snippet = _bounded_text(item.get("snippet"), MAX_EXCERPT)
            digest = hashlib.sha256(snippet.encode("utf-8")).hexdigest()
            if snippet:
                (excerpts_dir / f"{digest}.txt").write_text(snippet + "\n", encoding="utf-8")
            lead = {
                "path": _bounded_text(item.get("path"), 240),
                "line": item.get("line"),
                "excerpt": digest,
                "retrievalSource": _bounded_text(item.get("source"), 80),
            }
            leads.append(lead)
        context = _bounded_text(record.get("context"), MAX_EXCERPT)
        # A hook call is not an intervention unless it actually supplied a lead.
        # The caller already receives capability.available, so skipping empty
        # calls makes a broken or empty index visibly distinct from enrichment.
        if not context and not leads:
            continue
        writer.emit(
            "crux.intervened",
            {
                "callId": boundary.call_id if boundary else None,
                "matchStatus": "matched" if boundary else "unmatched",
                "matchMethod": "normalized-command" if boundary else None,
                "trigger": _bounded_text(record.get("tool_name"), 120),
                "intent": _bounded_text(record.get("intent_proxy"), 280),
                "evidence": leads,
                "insertedChars": len(context),
                "retrievalMode": retrieval_mode,
                "retrievalStatus": retrieval_status,
                "evidenceInjected": record.get("evidence_injected") is True,
                "toolReplaced": False,
            },
            at=boundary.at if boundary else record.get("timestamp"),
            source="crux-hook",
            raw_ref=f"hooks.jsonl:{line_number}",
        )
        for lead in leads:
            writer.emit(
                "evidence.observed",
                {**lead, "origin": "crux", "callId": boundary.call_id if boundary else None},
                at=boundary.at if boundary else record.get("timestamp"),
                source="crux-hook",
                raw_ref=f"hooks.jsonl:{line_number}",
            )
    return anomalies


def _find_hook_log(source: Path) -> Path | None:
    candidates = [
        source / "hooks.jsonl",
        source / "artifacts" / "logs" / "artifacts" / "crux" / "hook-events.jsonl",
    ]
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def _hook_retrieval_mode(hook_path: Path | None) -> str:
    if hook_path is None:
        return "native"
    modes = {
        str(record.get("retrieval_mode"))
        for record in _read_json_lines(hook_path)
        if record.get("retrieval_mode") in {"fts", "semantic"}
    }
    return next(iter(modes)) if len(modes) == 1 else ("mixed" if modes else "unknown")


def normalize(
    source: Path,
    output: Path,
    *,
    run_id: str | None = None,
    append: bool = False,
    repository: str | None = None,
    repository_pin: str | None = None,
    repository_label: str | None = None,
    task_label: str | None = None,
    public_label: str | None = None,
    public_task_hash: str | None = None,
) -> Path:
    """Write one self-contained sanitized replay bundle and return its run directory."""
    source = source.resolve()
    output = output.resolve()
    is_harbor = (source / "result.json").is_file() or (source / "agent").is_dir()
    result = _read_json(source / "result.json") if is_harbor else _read_json(source / "process.json")
    config = _read_json(source / "config.json") if is_harbor else _read_json(source / "manifest.json")
    metadata = _agent_metadata(result, config)
    selected_run_id = run_id or str(result.get("trial_name") or source.name)
    selected_run_id = re.sub(r"[^A-Za-z0-9._-]+", "-", selected_run_id).strip("-") or "run"

    run_dir = output / "runs" / selected_run_id
    excerpts_dir = output / "excerpts"
    experiment_path = output / "experiment.json"
    if run_dir.exists():
        raise FileExistsError(f"run already exists: {selected_run_id}; choose a unique run ID")
    elif experiment_path.exists() and not append:
        raise FileExistsError("experiment already exists; use --append with a unique run ID")
    run_dir.mkdir(parents=True, exist_ok=True)
    excerpts_dir.mkdir(parents=True, exist_ok=True)

    origin = _parse_time(
        (result.get("agent_execution") or {}).get("started_at")
        if isinstance(result.get("agent_execution"), dict)
        else result.get("started_at")
    )
    writer = EventWriter(selected_run_id, origin, [])
    trajectory = _read_json(source / "agent" / "trajectory.json")
    derived_task_hash = _validated_public_task_hash(public_task_hash) or _trajectory_task_hash(trajectory)
    task_hash = derived_task_hash
    task_hash = task_hash or hashlib.sha256(b"unspecified-public-task").hexdigest()
    repository_url = repository or ""
    pin = repository_pin or ""
    repo_label = repository_label or repository_url or "Unspecified repository"
    chosen_task_label = task_label or "Public task"
    chosen_public_label = public_label or f"{metadata['agent']} ({metadata['condition']})"
    provenance_complete = bool(derived_task_hash) and _explicit_provenance_is_valid(
        repository=repository,
        repository_pin=repository_pin,
        task_label=task_label,
        public_label=public_label,
    )
    agent_config = config.get("agent") if isinstance(config.get("agent"), dict) else {}
    agent_kwargs = agent_config.get("kwargs") if isinstance(agent_config.get("kwargs"), dict) else {}
    hook_path = _find_hook_log(source)
    retrieval_mode = _hook_retrieval_mode(hook_path)
    writer.emit(
        "run.started",
        {
            **metadata,
            "task": _bounded_text(chosen_task_label, 240),
            "taskHash": _bounded_text(task_hash, 128),
            "repository": _bounded_text(repository_url, 300),
            "repositoryPin": _bounded_text(pin, 128),
            "provenanceComplete": provenance_complete,
            "clockOrigin": origin.isoformat() if origin else None,
            "reasoningEffort": _bounded_text(agent_kwargs.get("reasoning_effort"), 40),
            "retrievalMode": retrieval_mode,
        },
        at=origin.isoformat() if origin else None,
        source="harbor" if is_harbor else "raw-run",
        raw_ref="result.json" if is_harbor else "manifest.json",
    )
    if metadata["condition"] == "on" or hook_path:
        writer.emit(
            "capability.available",
            {"name": "Crux boundary enrichment", "delivery": "PreToolUse hook"},
            source="harness",
            raw_ref="config.json" if is_harbor else "manifest.json",
        )

    final_holder: list[str] = []
    boundaries: list[ToolBoundary] = []
    if trajectory:
        _atif_events(writer, trajectory, final_holder=final_holder, boundaries=boundaries)
    else:
        raw_stream = source / "stdout.jsonl"
        if raw_stream.is_file():
            _raw_stream_events(writer, raw_stream, final_holder=final_holder, boundaries=boundaries)

    retrieval_anomalies = (
        _hook_events(writer, hook_path, excerpts_dir, boundaries=boundaries) if hook_path else []
    )

    status = _status(result)
    duration_ms = _duration_ms(result)
    final_path = source / "final.md"
    final_source = "final.md"
    if not final_path.is_file():
        answer_artifact = source / "artifacts" / "app" / "answer.md"
        if answer_artifact.is_file():
            final_path = answer_artifact
            final_source = "artifacts/app/answer.md"
    if final_path.is_file():
        final_holder[:] = [_bounded_text(final_path.read_text(encoding="utf-8", errors="replace"), MAX_FINAL)]
    captured_final = bool(final_holder and (status == "completed" or final_path.is_file()))
    if captured_final:
        writer.emit(
            "answer.final",
            {"text": final_holder[-1]},
            source="native-trajectory" if trajectory else "raw-stream",
            raw_ref=final_source if final_path.is_file() else "agent/trajectory.json",
        )

    error = result.get("exception_info") if isinstance(result.get("exception_info"), dict) else {}
    run_anomaly = _bounded_text(error.get("exception_type"), 120) if error else ""
    if retrieval_anomalies:
        run_anomaly = ",".join(sorted(set(retrieval_anomalies)))
    writer.emit(
        "run.finished",
        {
            "status": status,
            "durationMs": duration_ms,
            "anomaly": run_anomaly,
        },
        at=(result.get("agent_execution") or {}).get("finished_at") if isinstance(result.get("agent_execution"), dict) else result.get("finished_at"),
        source="harbor" if is_harbor else "raw-run",
        raw_ref="result.json" if is_harbor else "process.json",
    )
    writer.finalize()

    tool_calls = sum(1 for event in writer.events if event["type"] == "tool.called")
    score = {
        "conclusion": "unscored",
        "citationSupport": None,
        "toolCalls": tool_calls,
        "wallTimeMs": duration_ms,
        "notes": "Generated mechanically. Add human scoring without editing events.jsonl.",
    }
    manifest = {
        "schema": "crux.replay-run.v1",
        "runId": selected_run_id,
        "sourceKind": "harbor" if is_harbor else "raw-run",
        "agent": metadata,
        "status": status,
        "retrievalMode": retrieval_mode,
        "retrievalAnomalies": sorted(set(retrieval_anomalies)),
        "rawArtifacts": ["agent/trajectory.json", "hooks.jsonl"] if is_harbor else ["stdout.jsonl", "hooks.jsonl"],
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    with (run_dir / "events.jsonl").open("w", encoding="utf-8") as handle:
        for event in writer.events:
            handle.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
    final_document = (final_holder[-1] if captured_final else "No final answer captured.").rstrip() + "\n"
    (run_dir / "final.md").write_text(final_document, encoding="utf-8")
    (run_dir / "score.json").write_text(json.dumps(score, indent=2) + "\n", encoding="utf-8")

    existing = _read_json(experiment_path)
    existing_runs = existing.get("runs") if isinstance(existing.get("runs"), list) else []
    repository_id = hashlib.sha256(f"{repository_url or ''}\0{pin or ''}".encode()).hexdigest()[:12]
    task_id = hashlib.sha256(task_hash.encode()).hexdigest()[:12]
    run_entry = {
        "runId": selected_run_id,
        "label": _bounded_text(chosen_public_label, 160),
        "repositoryId": repository_id,
        "taskId": task_id,
        "provenanceComplete": provenance_complete,
    }
    runs = [item for item in existing_runs if isinstance(item, dict) and item.get("runId") != selected_run_id]
    runs.append(run_entry)
    existing_order = existing.get("presentationOrder") if isinstance(existing.get("presentationOrder"), list) else []
    presentation_order = [item for item in existing_order if isinstance(item, str) and item != selected_run_id]
    presentation_order.append(selected_run_id)
    existing_repositories = existing.get("repositories") if isinstance(existing.get("repositories"), list) else []
    repositories = [
        item for item in existing_repositories if isinstance(item, dict) and item.get("id") != repository_id
    ]
    repositories.append(
        {
            "id": repository_id,
            "url": _bounded_text(repository_url, 300),
            "pin": _bounded_text(pin, 128),
            "label": _bounded_text(repo_label, 160),
        }
    )
    existing_tasks = existing.get("tasks") if isinstance(existing.get("tasks"), list) else []
    tasks = [item for item in existing_tasks if isinstance(item, dict) and item.get("id") != task_id]
    tasks.append(
        {
            "id": task_id,
            "name": _bounded_text(chosen_task_label, 240),
            "label": _bounded_text(chosen_task_label, 160),
            "hash": _bounded_text(task_hash, 128),
        }
    )
    previous_complete = existing.get("provenanceComplete") is True if existing else True
    experiment = {
        "schema": "crux.replay.v1",
        "provenanceComplete": previous_complete and provenance_complete,
        "repositories": repositories,
        "tasks": tasks,
        "runs": runs,
        "presentationOrder": presentation_order,
    }
    experiment_path.write_text(json.dumps(experiment, indent=2) + "\n", encoding="utf-8")
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Harbor trial directory or raw Crux run directory")
    parser.add_argument("output", type=Path, help="Replay bundle directory to create or extend")
    parser.add_argument("--run-id", help="Public stable run identifier (defaults to the source trial name)")
    parser.add_argument("--append", action="store_true", help="Add a run and refuse to replace an existing run ID")
    parser.add_argument("--repository", required=True, help="Public repository URL or stable identifier")
    parser.add_argument("--repository-pin", required=True, help="Exact public repository commit")
    parser.add_argument("--repository-label", help="Public repository label")
    parser.add_argument("--task-label", required=True, help="Public task label")
    parser.add_argument("--public-label", required=True, help="Public run label")
    parser.add_argument("--public-task-hash", help="Stable SHA-256 of the shared public task prompt")
    args = parser.parse_args()
    run_dir = normalize(
        args.source,
        args.output,
        run_id=args.run_id,
        append=args.append,
        repository=args.repository,
        repository_pin=args.repository_pin,
        repository_label=args.repository_label,
        task_label=args.task_label,
        public_label=args.public_label,
        public_task_hash=args.public_task_hash,
    )
    print(run_dir)


if __name__ == "__main__":
    main()
