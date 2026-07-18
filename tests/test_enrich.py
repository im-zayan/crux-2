from __future__ import annotations

import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import json
import os
import io
from pathlib import Path
from unittest.mock import MagicMock, patch

from crux.bridge import ChunkHoundBridge, QueryHandler
from crux.hook import main as hook_main
from crux.enrich import (
    Evidence,
    RetrievalOutcome,
    _semantic_bridge_search,
    classify_pattern,
    grep_intent,
    grep_scope,
    normalize_semantic_query,
    retrieve,
    sanitize_evidence,
    search,
    validate_chunkhound_root,
)


class EnrichmentSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "index.sqlite3"
        connection = sqlite3.connect(self.database)
        connection.executescript(
            """
            CREATE TABLE documents (path TEXT PRIMARY KEY, content TEXT NOT NULL);
            CREATE VIRTUAL TABLE documents_fts USING fts5(path UNINDEXED, content);
            """
        )
        for path, content in {
            "order/payment.py": "payment reversal follows cancellation",
            "stock/reservations.py": "release stock reservations when cancelled",
        }.items():
            connection.execute("INSERT INTO documents VALUES (?, ?)", (path, content))
            connection.execute("INSERT INTO documents_fts VALUES (?, ?)", (path, content))
        connection.commit()
        connection.close()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_fts_results_are_unchanged_when_chunkhound_is_unavailable(self) -> None:
        with patch.dict(os.environ, {"CRUX_RETRIEVAL_MODE": "fts"}):
            items = search(self.database, "payment reversal", limit=3)
        self.assertEqual([item.path for item in items], ["order/payment.py"])

    def test_semantic_condition_never_merges_lexical_results(self) -> None:
        semantic = [
            Evidence(
                path="stock/reservations.py",
                line=1,
                snippet="release stock reservations when cancelled",
                score=0.9,
                source="chunkhound-host",
            )
        ]
        with patch.dict(os.environ, {"CRUX_RETRIEVAL_MODE": "semantic"}), patch(
            "crux.enrich._semantic_bridge_search",
            return_value=RetrievalOutcome(semantic, "semantic", "ok"),
        ):
            outcome = retrieve(self.database, "payment reversal", limit=3)
        self.assertEqual([item.path for item in outcome.evidence], ["stock/reservations.py"])
        self.assertEqual([item.source for item in outcome.evidence], ["chunkhound-host"])

    def test_unavailable_bridge_is_explicit_and_does_not_substitute_fts(self) -> None:
        env = {
            "CRUX_RETRIEVAL_MODE": "semantic",
            "CRUX_CHUNKHOUND_BRIDGE_URL": "http://host.docker.internal:8765/query",
            "CRUX_CHUNKHOUND_REVISION": "a" * 40,
            "CRUX_CHUNKHOUND_TIMEOUT_SECONDS": "3.5",
        }
        with patch.dict(os.environ, env, clear=False), patch(
            "urllib.request.urlopen", side_effect=urllib.error.URLError("offline")
        ):
            outcome = retrieve(self.database, "payment reversal", limit=3)
        self.assertEqual(outcome.evidence, [])
        self.assertEqual(outcome.status, "semantic_error")

    def test_bridge_timeout_is_explicit(self) -> None:
        env = {
            "CRUX_CHUNKHOUND_BRIDGE_URL": "http://host.docker.internal:8765/query",
            "CRUX_CHUNKHOUND_REVISION": "a" * 40,
            "CRUX_CHUNKHOUND_TIMEOUT_SECONDS": "4.2",
        }
        with patch.dict(os.environ, env, clear=False), patch(
            "urllib.request.urlopen", side_effect=TimeoutError
        ):
            outcome = _semantic_bridge_search("cancel order", 3)
        self.assertEqual(outcome.status, "semantic_timeout")

    def test_native_grep_pattern_is_the_intent(self) -> None:
        self.assertEqual(grep_intent("Grep", {"pattern": "payment release flow"}), "payment release flow")

    def test_bash_rg_pattern_is_extracted_without_command_noise(self) -> None:
        command = "cd repo && rg --glob '*.java' -n 'releaseOrderPayments|cancelOrder' applications/order"
        self.assertEqual(
            grep_intent("Bash", {"command": command}),
            "releaseOrderPayments|cancelOrder",
        )

    def test_git_grep_and_explicit_regexp_are_extracted(self) -> None:
        self.assertEqual(grep_intent("Bash", {"command": "git grep -n -e 'cancel order' -- src"}), "cancel order")

    def test_non_grep_shell_commands_are_not_intent_signals(self) -> None:
        for command in ("find . -name '*.xml'", "sed -n '1,80p' service.xml", "cat README.md"):
            self.assertIsNone(grep_intent("Bash", {"command": command}))

    def test_pipe_literals_are_normalized_for_semantic_retrieval(self) -> None:
        self.assertEqual(
            normalize_semantic_query("cancelOrder|cancelOrderItem|releaseOrderPayments"),
            "cancelOrder cancelOrderItem releaseOrderPayments",
        )
        self.assertEqual(normalize_semantic_query("cancel.*Order|ITEM_CANCELLED"), "cancel.*Order|ITEM_CANCELLED")

    def test_pattern_classification_recovers_the_cheap_router_signal(self) -> None:
        self.assertEqual(classify_pattern("cancelOrder|ITEM_CANCELLED"), "literal")
        self.assertEqual(classify_pattern("how does payment release flow"), "semantic")
        self.assertEqual(classify_pattern("export function .*cancel"), "structural")

    def test_native_grep_scope_is_made_repository_relative(self) -> None:
        self.assertEqual(
            grep_scope(
                "Grep",
                {
                    "path": "/repo/applications/order",
                    "_crux_cwd": "/repo",
                },
            ),
            "applications/order",
        )

    def test_bridge_output_is_sanitized(self) -> None:
        unsafe = Evidence(
            path="services/order.py",
            line=-4,
            snippet=(
                "api_key=super-secret Authorization: Bearer bearer-secret "
                "loaded from /Users/alice/private/config.json"
            ),
            score=2.0,
            source="chunkhound-host",
        )
        item = sanitize_evidence(unsafe)
        self.assertIsNotNone(item)
        assert item is not None
        self.assertEqual(item.line, 1)
        self.assertNotIn("super-secret", item.snippet)
        self.assertNotIn("bearer-secret", item.snippet)
        self.assertNotIn("/Users/", item.snippet)
        self.assertIsNone(sanitize_evidence(Evidence("../outside.py", 1, "x", 1.0)))

    def test_semantic_results_apply_score_threshold_and_path_deduplication(self) -> None:
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {
                "evidence": [
                    {"path": "low.py", "line": 1, "snippet": "weak", "score": 0.44},
                    {"path": "strong.py", "line": 2, "snippet": "first", "score": 0.91},
                    {"path": "strong.py", "line": 8, "snippet": "duplicate", "score": 0.88},
                ]
            }
        ).encode()
        env = {
            "CRUX_CHUNKHOUND_BRIDGE_URL": "http://host.docker.internal:8765/query",
            "CRUX_CHUNKHOUND_REVISION": "a" * 40,
            "CRUX_CHUNKHOUND_TIMEOUT_SECONDS": "10",
        }
        with patch.dict(os.environ, env, clear=False), patch(
            "urllib.request.urlopen", return_value=response
        ):
            outcome = _semantic_bridge_search("cancel order", 5)
        self.assertEqual([item.path for item in outcome.evidence], ["strong.py"])
        self.assertEqual(outcome.status, "ok")

    def test_voyage_index_requires_exact_revision_marker(self) -> None:
        revision = "a" * 40
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".chunkhound").mkdir()
            (root / ".chunkhound.json").write_text(
                json.dumps(
                    {
                        "embedding": {
                            "provider": "voyageai",
                            "api_key": "must-never-cross-the-bridge",
                        }
                    }
                ),
                encoding="utf-8",
            )
            marker = root / ".chunkhound" / "crux-index-revision"
            marker.write_text(revision, encoding="utf-8")
            git_outputs = [
                revision,
                "?? .chunkhound.json\n?? .chunkhound/\n?? .crux/\n?? .opencode/\n",
            ] * 2
            with patch("crux.enrich.subprocess.check_output", side_effect=git_outputs):
                self.assertTrue(validate_chunkhound_root(root, revision))
                marker.write_text("b" * 40, encoding="utf-8")
                self.assertFalse(validate_chunkhound_root(root, revision))


class BridgeRequestTests(unittest.TestCase):
    def test_revision_mismatch_is_rejected_before_query(self) -> None:
        server = ChunkHoundBridge(("127.0.0.1", 0), QueryHandler)
        server.repo = Path("/does/not/matter")
        server.revision = "a" * 40
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_port}/query",
            data=json.dumps(
                {"intent": "cancel order", "expected_revision": "b" * 40, "limit": 3}
            ).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(request, timeout=1)
            self.assertEqual(caught.exception.code, 409)
            caught.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=1)

    def test_busy_bridge_uses_a_bounded_queue_then_rejects(self) -> None:
        server = ChunkHoundBridge(("127.0.0.1", 0), QueryHandler)
        server.repo = Path("/does/not/matter")
        server.revision = "a" * 40
        server.cache = {}
        server.query_timeout = 5
        server.queue_timeout = 0.01
        server.query_lock = threading.Lock()
        server.query_lock.acquire()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_port}/query",
            data=json.dumps(
                {"intent": "cancel order", "expected_revision": "a" * 40, "limit": 3}
            ).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with patch("crux.bridge.validate_chunkhound_root", return_value=True), self.assertRaises(
                urllib.error.HTTPError
            ) as caught:
                urllib.request.urlopen(request, timeout=1)
            self.assertEqual(caught.exception.code, 503)
            caught.exception.close()
        finally:
            server.query_lock.release()
            server.shutdown()
            server.server_close()
            thread.join(timeout=1)


class HookTraceTests(unittest.TestCase):
    def test_trace_records_semantic_source_and_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            trace = Path(temp) / "trace.jsonl"
            item = Evidence("services/order.py", 8, "cancel order", 0.88, "chunkhound-host")
            payload = {
                "tool_name": "Bash",
                "tool_input": {"command": "rg -n cancel services/order.py"},
            }
            env = {
                "CRUX_INDEX": str(Path(temp) / "unused.sqlite3"),
                "CRUX_HOOK_TRACE": str(trace),
                "CRUX_CONTEXT_SENTINEL": "CRUX_CANARY_7F3A",
            }
            stdout = io.StringIO()
            with patch.dict(os.environ, env, clear=False), patch(
                "crux.hook.retrieve",
                return_value=RetrievalOutcome([item], "semantic", "ok"),
            ), patch("sys.stdin", io.StringIO(json.dumps(payload))), patch(
                "sys.stdout", stdout
            ):
                hook_main()
            record = json.loads(trace.read_text(encoding="utf-8"))
            self.assertEqual(record["retrieval_mode"], "semantic")
            self.assertEqual(record["retrieval_status"], "ok")
            self.assertEqual(record["retrieval_sources"], ["chunkhound-host"])
            self.assertTrue(record["evidence_injected"])
            self.assertFalse(record["tool_replaced"])
            hook_output = json.loads(stdout.getvalue())["hookSpecificOutput"]
            self.assertNotIn("permissionDecision", hook_output)
            self.assertNotIn("updatedInput", hook_output)
            self.assertIn("CRUX_CANARY_7F3A", hook_output["additionalContext"])

    def test_semantic_failure_is_traced_but_does_not_change_agent_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            trace = Path(temp) / "trace.jsonl"
            payload = {"tool_name": "Bash", "tool_input": {"command": "rg -n cancel ."}}
            env = {"CRUX_INDEX": str(Path(temp) / "unused.sqlite3"), "CRUX_HOOK_TRACE": str(trace)}
            stdout = io.StringIO()
            with patch.dict(os.environ, env, clear=False), patch(
                "crux.hook.retrieve", return_value=RetrievalOutcome([], "semantic", "semantic_timeout")
            ), patch("sys.stdin", io.StringIO(json.dumps(payload))), patch("sys.stdout", stdout):
                hook_main()
            self.assertEqual(json.loads(stdout.getvalue()), {})
            record = json.loads(trace.read_text(encoding="utf-8"))
            self.assertEqual(record["retrieval_status"], "semantic_timeout")
            self.assertFalse(record["tool_replaced"])


if __name__ == "__main__":
    unittest.main()
