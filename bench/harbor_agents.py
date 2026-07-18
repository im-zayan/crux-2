"""Thin Harbor adapters that add Crux to the native Codex and Claude agents."""

from __future__ import annotations

import json
import shlex
import tempfile
from pathlib import Path

from harbor.agents.installed.base import CliFlag
from harbor.agents.installed.claude_code import ClaudeCode
from harbor.agents.installed.codex import Codex


ROOT = Path(__file__).resolve().parents[1]
REMOTE_ROOT = "/opt/crux-runtime"
REMOTE_PACKAGE = f"{REMOTE_ROOT}/crux"
REMOTE_INDEX = f"{REMOTE_ROOT}/index.sqlite3"
HOOK_TRACE = "/logs/artifacts/crux/hook-events.jsonl"
HOOK_COMMAND = (
    f"env PYTHONPATH={REMOTE_ROOT} CRUX_INDEX={REMOTE_INDEX} "
    f"CRUX_HOOK_TRACE={HOOK_TRACE} python3 -m crux.hook"
)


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
                            "command": HOOK_COMMAND,
                            "timeout": 10,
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
                "if [ ! -d /app/.git ]; then "
                "git -C /app init -q && "
                "git -C /app config user.email crux@example.invalid && "
                "git -C /app config user.name Crux && "
                "git -C /app add -A; "
                "fi; "
                f"python3 {REMOTE_PACKAGE}/index.py /app {REMOTE_INDEX}"
            ),
            timeout_sec=180,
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
