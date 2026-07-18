from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from bench.normalize import MAX_FINAL, ToolBoundary, _match_boundary, normalize


ROOT = Path(__file__).resolve().parents[1]
SUCCESS_FIXTURE = ROOT / "demo/fixtures/qualification-codex-crux-success"


class NormalizeTests(unittest.TestCase):
    def read_events(self, run_dir: Path) -> list[dict]:
        return [json.loads(line) for line in (run_dir / "events.jsonl").read_text().splitlines()]

    def make_raw(
        self,
        root: Path,
        *,
        agent: str = "codex",
        exit_code: int = 0,
        stdout: list[dict] | None = None,
        hooks: list[dict] | None = None,
        manifest: dict | None = None,
    ) -> Path:
        root.mkdir()
        (root / "manifest.json").write_text(
            json.dumps({"agent": agent, "model": "demo", **(manifest or {})})
        )
        (root / "process.json").write_text(
            json.dumps(
                {
                    "started_at": "2026-07-18T12:00:00Z",
                    "finished_at": "2026-07-18T12:00:04Z",
                    "exit_code": exit_code,
                }
            )
        )
        if stdout is not None:
            (root / "stdout.jsonl").write_text("".join(json.dumps(item) + "\n" for item in stdout))
        if hooks is not None:
            (root / "hooks.jsonl").write_text("".join(json.dumps(item) + "\n" for item in hooks))
        return root

    def make_harbor_trial(
        self,
        root: Path,
        *,
        task_checksum: str = "a" * 64,
        prompt: str = "Explain cancellation behavior.",
    ) -> Path:
        root.mkdir()
        (root / "agent").mkdir()
        (root / "result.json").write_text(
            json.dumps(
                {
                    "task_name": "synthetic-qualification",
                    "task_checksum": task_checksum,
                    "finished_at": "2026-07-18T12:00:04Z",
                    "exception_info": {"exception_type": "SyntheticFailure"},
                    "agent_execution": {
                        "started_at": "2026-07-18T12:00:00Z",
                        "finished_at": "2026-07-18T12:00:04Z",
                    },
                    "agent_info": {"name": "codex", "model_info": {"name": "demo"}},
                }
            )
        )
        (root / "config.json").write_text(json.dumps({"agent": {"name": "codex"}}))
        (root / "agent/trajectory.json").write_text(
            json.dumps(
                {
                    "steps": [
                        {
                            "step_id": 1,
                            "timestamp": "2026-07-18T12:00:01Z",
                            "source": "user",
                            "message": f"<permissions instructions>private setup</permissions instructions>{prompt}",
                        },
                        {
                            "step_id": 2,
                            "timestamp": "2026-07-18T12:00:02Z",
                            "source": "agent",
                            "message": "Inspecting the repository.",
                            "tool_calls": [
                                {
                                    "tool_call_id": "c1",
                                    "function_name": "exec",
                                    "arguments": {"command": "rg cancel"},
                                },
                                {
                                    "tool_call_id": "c2",
                                    "function_name": "exec",
                                    "arguments": {"command": "rg payment"},
                                },
                            ],
                        },
                    ]
                }
            )
        )
        return root

    def test_harbor_partial_trial_is_replayable_without_ignored_raw_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = self.make_harbor_trial(Path(temp) / "trial")
            run_dir = normalize(source, Path(temp) / "bundle", run_id="qualification-codex-on")
            events = self.read_events(run_dir)

            self.assertEqual(events[0]["type"], "run.started")
            self.assertEqual(events[-1]["type"], "run.finished")
            self.assertEqual(events[-1]["payload"]["status"], "failed")
            self.assertEqual(sum(event["type"] == "tool.called" for event in events), 2)
            self.assertNotIn("answer.final", [event["type"] for event in events])
            rendered = "\n".join(json.dumps(event) for event in events)
            self.assertNotIn("<permissions instructions>", rendered)
            self.assertEqual((run_dir / "final.md").read_text(), "No final answer captured.\n")
            self.assertTrue((run_dir / "score.json").is_file())

    def test_hook_is_correlated_to_call_and_forced_inside_its_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = self.make_raw(
                Path(temp) / "raw",
                agent="codex-crux",
                stdout=[
                    {
                        "type": "command_execution",
                        "timestamp": "2026-07-18T12:00:01Z",
                        "item": {"id": "c1", "command": "rg cancel", "aggregated_output": "one"},
                    },
                    {
                        "type": "command_execution",
                        "timestamp": "2026-07-18T12:00:03Z",
                        "item": {
                            "id": "c2",
                            "arguments": {
                                "input": "const r = exec({cmd: \"rg payment\\nrg history\"});"
                            },
                            "aggregated_output": "two",
                        },
                    },
                ],
                hooks=[
                    {
                        # Deliberate clock skew: matching identity, not this
                        # timestamp, must anchor the intervention to c2.
                        "timestamp": "2026-07-18T12:00:20Z",
                        "tool_name": "Bash",
                        "tool_input": {"command": "rg payment\nrg history"},
                        "intent_proxy": "rg payment\nrg history",
                        "context": "lead",
                        "evidence": [
                            {"path": "config/service_rules.xml", "line": 2, "snippet": "release reservation"}
                        ],
                    }
                ],
            )
            output = Path(temp) / "bundle"
            events = self.read_events(normalize(source, output, run_id="raw-on"))
            event_types = [event["type"] for event in events]

            intervention = event_types.index("crux.intervened")
            matched = events[intervention]["payload"]
            self.assertEqual(matched["callId"], "c2")
            self.assertEqual(matched["matchStatus"], "matched")
            second_called = next(
                i for i, event in enumerate(events) if event["type"] == "tool.called" and event["payload"]["callId"] == "c2"
            )
            second_returned = next(
                i for i, event in enumerate(events) if event["type"] == "tool.returned" and event["payload"]["callId"] == "c2"
            )
            self.assertLess(second_called, intervention)
            self.assertLess(intervention, second_returned)
            self.assertEqual(events[second_called]["atMs"], events[intervention]["atMs"])
            self.assertEqual([event["seq"] for event in events], list(range(1, len(events) + 1)))
            self.assertEqual([event["atMs"] for event in events], sorted(event["atMs"] for event in events))
            excerpt = next((output / "excerpts").glob("*.txt"))
            self.assertEqual(excerpt.read_text(), "release reservation\n")

    def test_unmatched_hook_is_explicit_and_never_inherits_a_call_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(
                root / "raw",
                agent="codex-crux",
                stdout=[
                    {
                        "type": "command_execution",
                        "timestamp": "2026-07-18T12:00:01Z",
                        "item": {"id": "c1", "command": "rg orders", "aggregated_output": "one"},
                    }
                ],
                hooks=[
                    {
                        "timestamp": "2026-07-18T12:00:02Z",
                        "tool_name": "Bash",
                        "tool_input": {"command": "python unrelated.py"},
                        "context": "lead",
                    }
                ],
            )
            events = self.read_events(normalize(source, root / "bundle", run_id="unmatched"))
            intervention = next(event for event in events if event["type"] == "crux.intervened")

            self.assertIsNone(intervention["payload"]["callId"])
            self.assertEqual(intervention["payload"]["matchStatus"], "unmatched")

    def test_empty_boundary_never_matches_and_ambiguous_containment_is_refused(self) -> None:
        empty = ToolBoundary("empty", "2026-07-18T12:00:01Z", "")
        ambiguous = [
            ToolBoundary("one", "2026-07-18T12:00:01Z", "wrapper rg orders"),
            ToolBoundary("two", "2026-07-18T12:00:02Z", "other rg orders"),
        ]

        self.assertIsNone(_match_boundary({"tool_input": {"command": "rg orders"}}, [empty]))
        self.assertIsNone(_match_boundary({"tool_input": {"command": "rg orders"}}, ambiguous))
        self.assertFalse(any(boundary.matched for boundary in ambiguous))

    def test_checked_in_success_fixture_has_interventions_mid_trace(self) -> None:
        run_dir = SUCCESS_FIXTURE / "runs/qualification-codex-crux-success"
        events = self.read_events(run_dir)
        event_types = [event["type"] for event in events]
        first_intervention = event_types.index("crux.intervened")
        last_call = max(i for i, event in enumerate(events) if event["type"] == "tool.called")

        self.assertLess(first_intervention, last_call)
        self.assertLess(events[first_intervention]["atMs"], events[-1]["atMs"])
        self.assertEqual([event["atMs"] for event in events], sorted(event["atMs"] for event in events))

    def test_append_is_explicit_and_collisions_never_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "bundle"
            first = self.make_raw(root / "native", agent="codex")
            second = self.make_raw(root / "crux", agent="codex-crux")
            normalize(first, output, run_id="native")
            first_manifest = (output / "runs/native/manifest.json").read_text()
            with self.assertRaises(FileExistsError):
                normalize(second, output, run_id="crux")
            self.assertFalse((output / "runs/crux").exists())
            normalize(second, output, run_id="crux", append=True)
            experiment = json.loads((output / "experiment.json").read_text())

            self.assertEqual(experiment["presentationOrder"], ["native", "crux"])
            self.assertEqual([run["runId"] for run in experiment["runs"]], ["native", "crux"])
            self.assertEqual((output / "runs/native/manifest.json").read_text(), first_manifest)
            with self.assertRaises(FileExistsError):
                normalize(second, output, run_id="crux", append=True)

    def test_experiment_and_run_started_preserve_explicit_public_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(
                root / "raw",
            )
            output = root / "bundle"
            task_hash = "b" * 64
            run_dir = normalize(
                source,
                output,
                run_id="provenance",
                repository="https://github.com/apache/ofbiz-framework",
                repository_pin="2bc6eefafc91857d2de72c968e1b197790f5451d",
                repository_label="Apache OFBiz",
                task_label="OFBiz cancellation semantics",
                public_label="Codex + Crux",
                public_task_hash=task_hash,
            )
            started = self.read_events(run_dir)[0]["payload"]
            experiment = json.loads((output / "experiment.json").read_text())

            self.assertEqual(started["repository"], "https://github.com/apache/ofbiz-framework")
            self.assertEqual(started["repositoryPin"], "2bc6eefafc91857d2de72c968e1b197790f5451d")
            self.assertEqual(started["task"], "OFBiz cancellation semantics")
            self.assertEqual(started["taskHash"], task_hash)
            self.assertTrue(started["provenanceComplete"])
            self.assertIn("clockOrigin", started)
            self.assertEqual(experiment["runs"][0]["label"], "Codex + Crux")
            self.assertEqual(experiment["presentationOrder"], ["provenance"])
            self.assertEqual(experiment["repositories"][0]["pin"], "2bc6eefafc91857d2de72c968e1b197790f5451d")
            self.assertEqual(experiment["repositories"][0]["label"], "Apache OFBiz")
            self.assertEqual(experiment["tasks"][0]["hash"], task_hash)
            self.assertTrue(experiment["provenanceComplete"])

    def test_raw_config_private_provenance_is_never_exported_automatically(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(
                root / "raw",
                manifest={
                    "repository": "ssh://git@private.corp.invalid/secret.git",
                    "repository_label": "Project Nightshade",
                    "task_name": "customer-acquisition-private-host",
                    "public_label": "VIP customer run",
                },
            )
            output = root / "bundle"
            run_dir = normalize(source, output, run_id="private-source")
            rendered = (run_dir / "events.jsonl").read_text() + (output / "experiment.json").read_text()

            for private in ("private.corp.invalid", "Project Nightshade", "customer-acquisition", "VIP customer"):
                self.assertNotIn(private, rendered)
            self.assertFalse(json.loads((output / "experiment.json").read_text())["provenanceComplete"])

    def test_public_task_hash_must_be_an_explicit_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(root / "raw")
            with self.assertRaisesRegex(ValueError, "64 hexadecimal"):
                normalize(source, root / "bundle", public_task_hash="please hash this for me")

    def test_provenance_rejects_non_commit_pin_and_non_public_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(root / "raw")
            run_dir = normalize(
                source,
                root / "bundle",
                repository="synthetic://qualification",
                repository_pin="qualification-v1",
                task_label="Qualification",
                public_label="Codex native",
                public_task_hash="b" * 64,
            )
            started = self.read_events(run_dir)[0]["payload"]
            self.assertFalse(started["provenanceComplete"])

    def test_harbor_checksum_is_not_exported(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            checksum = "1" * 64
            source = self.make_harbor_trial(root / "trial", task_checksum=checksum, prompt="Public task")
            output = root / "bundle"
            normalize(source, output, run_id="native")
            rendered = (output / "runs" / "native" / "events.jsonl").read_text()
            self.assertNotIn("sourceTaskChecksum", rendered)

    def test_pair_identity_uses_public_prompt_not_raw_harbor_checksum(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = self.make_harbor_trial(root / "first", task_checksum="1" * 64, prompt="Same public task")
            second = self.make_harbor_trial(root / "second", task_checksum="2" * 64, prompt="Same public task")
            output = root / "bundle"
            normalize(first, output, run_id="native")
            normalize(second, output, run_id="crux", append=True)
            experiment = json.loads((output / "experiment.json").read_text())

            self.assertEqual(experiment["runs"][0]["taskId"], experiment["runs"][1]["taskId"])
            self.assertEqual(len(experiment["tasks"]), 1)
            self.assertNotEqual(experiment["tasks"][0]["hash"], "1" * 64)
            self.assertNotEqual(experiment["tasks"][0]["hash"], "2" * 64)

    def test_secrets_envelopes_and_internal_ids_are_scrubbed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(
                root / "raw",
                stdout=[
                    {
                        "type": "command_execution",
                        "timestamp": "2026-07-18T12:00:01Z",
                        "item": {
                            "id": "c1",
                            "arguments": {
                                "api_key": "fixture-api-key-value",
                                "session_id": "raw-session-123",
                                "nested": {"password": "hunter2", "safe": "keep"},
                                "command": "TOKEN=abc123 request Authorization: Bearer sample https://user:pass@example.test",
                            },
                            "output": "OPENAI_API_KEY=fixture-output-value\n{\"session_id\": \"embedded-session-456\"}\n-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----",
                        },
                    },
                    {
                        "type": "agent_message",
                        "timestamp": "2026-07-18T12:00:02Z",
                        "item": {
                            "text": "<environment_context>host details</environment_context>\nExplain cancellation behavior."
                        },
                    },
                ],
            )
            events = self.read_events(normalize(source, root / "bundle", run_id="scrubbed"))
            rendered = "\n".join(json.dumps(event) for event in events)

            for secret in ("fixture-api-key-value", "raw-session-123", "embedded-session-456", "hunter2", "abc123", "sample", "user:pass", "fixture-output-value"):
                self.assertNotIn(secret, rendered)
            self.assertNotIn("<environment_context>", rendered)
            self.assertIn("Explain cancellation behavior.", rendered)
            self.assertIn("<redacted>", rendered)
            self.assertIn('"safe": "keep"', rendered)

    def test_final_answer_has_separate_larger_budget(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(root / "raw")
            final = "A" * 5_000 + "\nLAST-CLAIM"
            (source / "final.md").write_text(final)
            run_dir = normalize(source, root / "bundle", run_id="long-final")
            events = self.read_events(run_dir)
            answer = next(event for event in events if event["type"] == "answer.final")["payload"]["text"]

            self.assertGreater(len(answer), 1_400)
            self.assertLessEqual(len(answer), MAX_FINAL)
            self.assertTrue(answer.endswith("LAST-CLAIM"))
            self.assertTrue((run_dir / "final.md").read_text().rstrip().endswith("LAST-CLAIM"))

    def test_raw_nonzero_exit_is_failed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(root / "raw", exit_code=1)
            run_dir = normalize(source, root / "bundle", run_id="raw-failed")
            self.assertEqual(self.read_events(run_dir)[-1]["payload"]["status"], "failed")

    def test_empty_hook_call_is_not_reported_as_an_intervention(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = self.make_raw(
                root / "raw",
                agent="codex-crux",
                hooks=[{"timestamp": 1, "tool_name": "Bash", "evidence": [], "context": ""}],
            )
            run_dir = normalize(source, root / "bundle", run_id="empty-hook")
            self.assertNotIn("crux.intervened", [event["type"] for event in self.read_events(run_dir)])


if __name__ == "__main__":
    unittest.main()
