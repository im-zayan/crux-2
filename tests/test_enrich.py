from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from crux.enrich import Evidence, search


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
        with patch("crux.enrich._chunkhound_search", return_value=[]):
            items = search(self.database, "payment reversal", limit=3)
        self.assertEqual([item.path for item in items], ["order/payment.py"])

    def test_semantic_and_lexical_results_are_interleaved(self) -> None:
        semantic = [
            Evidence(
                path="stock/reservations.py",
                line=1,
                snippet="release stock reservations when cancelled",
                score=0.9,
            )
        ]
        with patch("crux.enrich._chunkhound_search", return_value=semantic):
            items = search(self.database, "payment reversal", limit=3)
        self.assertEqual(
            [item.path for item in items],
            ["stock/reservations.py", "order/payment.py"],
        )


if __name__ == "__main__":
    unittest.main()
