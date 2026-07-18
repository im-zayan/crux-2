"""Thin Harbor adapters that add Crux to native coding agents."""

from __future__ import annotations

import json
import math
import os
import shlex
import tempfile
from pathlib import Path
from urllib.parse import urlparse, urlunparse

from harbor.agents.installed.base import CliFlag
from harbor.agents.installed.claude_code import ClaudeCode
from harbor.agents.installed.codex import Codex
from harbor.agents.installed.qwen_code import QwenCode


ROOT = Path(__file__).resolve().parents[1]
REMOTE_ROOT = "/opt/crux-runtime"
REMOTE_PACKAGE = f"{REMOTE_ROOT}/crux"
REMOTE_INDEX = f"{REMOTE_ROOT}/index.sqlite3"
HOOK_TRACE = "/logs/artifacts/crux/hook-events.jsonl"


def _semantic_settings() -> tuple[str, str, float] | None:
    if os.environ.get("CRUX_RETRIEVAL_MODE", "fts") != "semantic":
        return None
    bridge_url = os.environ.get("CRUX_CHUNKHOUND_BRIDGE_URL")
    revision = os.environ.get("CRUX_CHUNKHOUND_REVISION")
    timeout_value = os.environ.get("CRUX_CHUNKHOUND_TIMEOUT_SECONDS")
    if not bridge_url or not revision or not timeout_value:
        raise RuntimeError("semantic mode requires bridge URL, revision, and measured timeout")
    parsed = urlparse(bridge_url)
    if parsed.scheme != "http" or parsed.hostname != "host.docker.internal":
        raise RuntimeError("Harbor semantic bridge must use http://host.docker.internal")
    try:
        timeout = float(timeout_value)
    except ValueError as error:
        raise RuntimeError("invalid semantic bridge timeout") from error
    if not 0.1 <= timeout <= 60.0:
        raise RuntimeError("semantic bridge timeout must be between 0.1 and 60 seconds")
    health_url = urlunparse(parsed._replace(path="/health", params="", query="", fragment=""))
    return health_url, revision, timeout


def _hook_command() -> str:
    values = {
        "PYTHONPATH": REMOTE_ROOT,
        "CRUX_INDEX": REMOTE_INDEX,
        "CRUX_HOOK_TRACE": HOOK_TRACE,
        "CRUX_RETRIEVAL_MODE": os.environ.get("CRUX_RETRIEVAL_MODE", "fts"),
    }
    bridge_url = os.environ.get("CRUX_CHUNKHOUND_BRIDGE_URL")
    revision = os.environ.get("CRUX_CHUNKHOUND_REVISION")
    if bridge_url and revision:
        values["CRUX_CHUNKHOUND_BRIDGE_URL"] = bridge_url
        values["CRUX_CHUNKHOUND_REVISION"] = revision
    timeout = os.environ.get("CRUX_CHUNKHOUND_TIMEOUT_SECONDS")
    if timeout:
        values["CRUX_CHUNKHOUND_TIMEOUT_SECONDS"] = timeout
    assignments = " ".join(f"{key}={shlex.quote(value)}" for key, value in values.items())
    return f"env {assignments} python3 -m crux.hook"


def _hook_timeout() -> int:
    if os.environ.get("CRUX_RETRIEVAL_MODE") != "semantic":
        return 4
    try:
        return max(4, math.ceil(float(os.environ["CRUX_CHUNKHOUND_TIMEOUT_SECONDS"]) + 2))
    except (KeyError, ValueError):
        return 4


def _hooks() -> dict:
    return {
        "description": "Crux Build Week boundary enrichment",
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Bash",
                    "hooks": [
                        {
                            "type": "command",
                            "command": _hook_command(),
                            "timeout": _hook_timeout(),
                        }
                    ],
                }
            ]
        },
    }


class _CruxMixin:
    """Upload the shared runtime and build an index inside the trial."""

    async def setup(self, environment) -> None:
        await super().setup(environment)
        await self.exec_as_root(
            environment,
            command=f"mkdir -p {REMOTE_PACKAGE} /logs/artifacts/crux",
        )
        with tempfile.TemporaryDirectory(prefix="crux-harbor-") as temp:
            bundle = Path(temp) / "crux"
            bundle.mkdir()
            for source in (ROOT / "crux").glob("*.py"):
                (bundle / source.name).write_bytes(source.read_bytes())
            await environment.upload_dir(bundle, REMOTE_PACKAGE)

        await self.exec_as_root(
            environment,
            command=(
                "set -euo pipefail; "
                "apt-get update >/dev/null && "
                "apt-get install -y git python3 >/dev/null; "
                "test -d /app/.git; "
                f"python3 {REMOTE_PACKAGE}/index.py /app {REMOTE_INDEX}"
            ),
            timeout_sec=180,
        )
        settings = _semantic_settings()
        if settings:
            health_url, revision, timeout = settings
            check = (
                "import json,sys,urllib.request; "
                "data=json.loads(urllib.request.urlopen(sys.argv[1], timeout=5).read()); "
                "assert data.get('ready') is True; "
                "assert data.get('revision') == sys.argv[2]; "
                "assert float(sys.argv[3]) >= float(data['warm_query_seconds'])"
            )
            await self.exec_as_root(
                environment,
                command=(
                    f"python3 -c {shlex.quote(check)} {shlex.quote(health_url)} "
                    f"{shlex.quote(revision)} {shlex.quote(str(timeout))}"
                ),
                timeout_sec=10,
            )

    async def _write_json(self, environment, path: str, value: dict) -> None:
        encoded = shlex.quote(json.dumps(value, indent=2))
        await self.exec_as_agent(
            environment,
            command=f"mkdir -p $(dirname {shlex.quote(path)}) && printf %s {encoded} > {shlex.quote(path)}",
        )


class CruxCodex(_CruxMixin, Codex):
    """Harbor's native Codex adapter with one vetted Crux hook added."""

    CLI_FLAGS = [
        *Codex.CLI_FLAGS,
        CliFlag(
            "bypass_hook_trust",
            cli="--dangerously-bypass-hook-trust",
            type="bool",
            default=True,
        ),
    ]

    @staticmethod
    def name() -> str:
        return "codex-crux"

    async def run(self, instruction, environment, context) -> None:
        await self._write_json(environment, "/tmp/codex-home/hooks.json", _hooks())
        await self.exec_as_agent(
            environment,
            command=(
                "mkdir -p /tmp/codex-home && "
                "printf '%s\n' '[features]' 'hooks = true' > /tmp/codex-home/config.toml"
            ),
        )
        await super().run(instruction, environment, context)


class CruxClaude(_CruxMixin, ClaudeCode):
    """Harbor's native Claude Code adapter with one Crux hook added."""

    @staticmethod
    def name() -> str:
        return "claude-code-crux"

    async def run(self, instruction, environment, context) -> None:
        await self._write_json(
            environment,
            "/logs/agent/sessions/settings.json",
            _hooks(),
        )
        await super().run(instruction, environment, context)


class CruxQwen(_CruxMixin, QwenCode):
    """Qwen Code with a disclosed Crux preflight context block.

    Qwen Code does not expose the same PreToolUse hook seam as Codex, so this
    condition enriches the initial task once instead of pretending the harnesses
    are identical.
    """

    @staticmethod
    def name() -> str:
        return "qwen-code-crux"

    async def run(self, instruction, environment, context) -> None:
        query = shlex.quote(instruction)
        command = (
            f"PYTHONPATH={REMOTE_ROOT} python3 -c "
            + shlex.quote(
                "import sys; from pathlib import Path; "
                "from crux.enrich import format_evidence, search; "
                "print(format_evidence(search(Path(sys.argv[1]), sys.argv[2]), sys.argv[2]))"
            )
            + f" {shlex.quote(REMOTE_INDEX)} {query}"
        )
        result = await self.exec_as_agent(environment, command=command, timeout_sec=15)
        evidence = (result.stdout or "").strip()
        enriched = instruction
        if evidence:
            enriched += (
                "\n\n[Harness disclosure: Crux supplied this preflight evidence block; "
                "verify every lead in the checkout.]\n" + evidence
            )
        await super().run(enriched, environment, context)
