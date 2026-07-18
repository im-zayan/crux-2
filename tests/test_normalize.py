from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from bench.normalize import normalize


ROOT = Path(__file__).resolve().parents[1]
FAILED_HARBOR_TRIAL = (
    ROOT
    / "runs/harbor/qualification-codex/2026-07-18__13-09-20/qualification__XnZwRjU"
)


class NormalizeTests(unittest.TestCase):
    def read_events(self, run_dir: Path) -> list[dict]:
        return [json.loads(line) for line in (run_dir / "events.jsonl").read_text().splitlines()]

    def test_harbor_partial_trial_is_replayable_without_system_prompt(self) -> None:
        self.assertTrue(FAILED_HARBOR_TRIAL.is_dir(), "qualification artifact is required")
        with tempfile.TemporaryDirectory() as temp:
            run_dir = normalize(FAILED_HARBOR_TRIAL, Path(temp) / "bundle", run_id="qualification-codex-on")
            events = self.read_events(run_dir)

            self.assertEqual(events[0]["type"], "run.started")
            self.assertEqual(events[-1]["type"], "run.finished")
            self.assertEqual(events[-1]["payload"]["status"], "failed")
            self.assertGreater(sum(event["type"] == "tool.called" for event in events), 1)
            self.assertNotIn("answer.final", [event["type"] for event in events])
            rendered = "\n".join(json.dumps(event) for event in events)
            self.assertNotIn("<permissions instructions>", rendered)
            self.assertEqual((run_dir / "final.md").read_text(), "No final answer captured.\n")
            self.assertTrue((run_dir / "score.json").is_file())

    def test_raw_stream_and_hook_create_portable_intervention_and_excerpt(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "raw"
            source.mkdir()
            (source / "manifest.json").write_text(json.dumps({"agent": "codex-crux", "model": "demo"}))
            (source / "process.json").write_text(json.dumps({"started_at": "2026-07-18T12:00:00Z", "finished_at": "2026-07-18T12:00:03Z", "exit_code": 0}))
            (source / "stdout.jsonl").write_text(
                json.dumps({"type": "command_execution", "timestamp": "2026-07-18T12:00:01Z", "item": {"id": "c1", "command": "rg cancel src/orders.py", "aggregated_output": "src/orders.py:4"}})
                + "\n"
                + json.dumps({"type": "agent_message", "timestamp": "2026-07-18T12:00:02Z", "item": {"text": "The direct state change is in src/orders.py:4."}})
                + "\n"
            )
            (source / "hooks.jsonl").write_text(
                json.dumps({"timestamp": 1784376001, "tool_name": "Bash", "intent_proxy": "cancel allocation", "context": "lead", "evidence": [{"path": "config/service_rules.xml", "line": 2, "snippet": "release reservation"}]})
                + "\n"
            )
            output = Path(temp) / "bundle"
            run_dir = normalize(source, output, run_id="raw-on")
            events = self.read_events(run_dir)

            self.assertIn("crux.intervened", [event["type"] for event in events])
            self.assertIn("evidence.observed", [event["type"] for event in events])
            excerpt = next((output / "excerpts").glob("*.txt"))
            self.assertEqual(excerpt.read_text(), "release reservation\n")
            self.assertEqual((run_dir / "manifest.json").is_file(), True)

    def test_raw_nonzero_exit_is_failed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "raw"
            source.mkdir()
            (source / "process.json").write_text(json.dumps({"started_at": "2026-07-18T12:00:00Z", "finished_at": "2026-07-18T12:00:01Z", "exit_code": 1}))
            run_dir = normalize(source, Path(temp) / "bundle", run_id="raw-failed")
            self.assertEqual(self.read_events(run_dir)[-1]["payload"]["status"], "failed")

    def test_empty_hook_call_is_not_reported_as_an_intervention(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "raw"
            source.mkdir()
            (source / "manifest.json").write_text(json.dumps({"agent": "codex-crux"}))
            (source / "hooks.jsonl").write_text(json.dumps({"timestamp": 1, "tool_name": "Bash", "evidence": [], "context": ""}) + "\n")
            run_dir = normalize(source, Path(temp) / "bundle", run_id="empty-hook")
            self.assertNotIn("crux.intervened", [event["type"] for event in self.read_events(run_dir)])


if __name__ == "__main__":
    unittest.main()
