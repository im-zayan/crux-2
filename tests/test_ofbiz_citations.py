from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


HELPER = (
    Path(__file__).parents[1]
    / "bench/harbor/tasks/ofbiz-cancel/tests/citation_check.py"
)
SPEC = importlib.util.spec_from_file_location("citation_check", HELPER)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CitationCheckTests(unittest.TestCase):
    def test_accepts_common_styles_only_when_file_and_line_exist(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "applications/order/src/OrderServices.java"
            source.parent.mkdir(parents=True)
            source.write_text("one\ntwo\nthree\n", encoding="utf-8")
            text = """
            `applications/order/src/OrderServices.java:2`
            **File:** `order/src/OrderServices.java`, Lines 3-9
            `Missing.java:1`
            `OrderServices.java:99`
            """
            self.assertEqual(
                MODULE.supported_citations(text, root),
                {
                    ("applications/order/src/OrderServices.java", 2),
                    ("applications/order/src/OrderServices.java", 3),
                },
            )

    def test_ambiguous_basename_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for prefix in ("applications/order", "applications/product"):
                source = root / prefix / "Same.xml"
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text("one\n", encoding="utf-8")
            self.assertEqual(MODULE.supported_citations("`Same.xml:1`", root), set())


if __name__ == "__main__":
    unittest.main()
