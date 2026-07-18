from pathlib import Path


answer_path = Path("/app/answer.md")
assert answer_path.exists(), "agent did not write /app/answer.md"
answer = answer_path.read_text(encoding="utf-8").lower()
for expected in (
    "src/orders.py",
    "config/service_rules.xml",
    "nearest_slot",
    "void_requested",
):
    assert expected in answer, f"answer missing {expected!r}"
assert "send_full_cancellation_notice" in answer, "missing conditional notification rule"
