#!/usr/bin/env bash
# Blind cross-vendor judge for a live answer pair.
#
#   blind-judge.sh judge  <native-answer.md> <enriched-answer.md> <question.md> <checkout-dir> <revision> <outdir>
#   blind-judge.sh reveal <outdir>
#
# `judge` coin-flips the A/B order, seals the mapping in <outdir>/mapping.json
# (do NOT open it on stage), sends the blinded prompt to a fresh Fable instance
# in headless print mode with read-only tools, and streams the verdict to the
# terminal and <outdir>/verdict.md. `reveal` prints the sealed mapping.

set -euo pipefail

MODEL="claude-fable-5"
HERE="$(cd "$(dirname "$0")" && pwd)"
TEMPLATE="$HERE/judge-prompt.md"

case "${1:-}" in
  judge)
    NATIVE="$2"; ENRICHED="$3"; QUESTION="$4"; CHECKOUT="$5"; REVISION="$6"; OUTDIR="$7"
    mkdir -p "$OUTDIR"
    for f in "$NATIVE" "$ENRICHED" "$QUESTION" "$TEMPLATE"; do
      [ -s "$f" ] || { echo "missing or empty: $f" >&2; exit 1; }
    done
    ACTUAL="$(git -C "$CHECKOUT" rev-parse HEAD)"
    [ "$ACTUAL" = "$REVISION" ] || { echo "checkout is at $ACTUAL, expected $REVISION" >&2; exit 1; }

    # Coin flip, sealed. A=native on heads, A=enriched on tails.
    if [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) -eq 0 ]; then
      A_FILE="$NATIVE"; B_FILE="$ENRICHED"; A_IS="native"; B_IS="enriched"
    else
      A_FILE="$ENRICHED"; B_FILE="$NATIVE"; A_IS="enriched"; B_IS="native"
    fi
    printf '{"A":"%s","B":"%s","sealed_at":"%s"}\n' "$A_IS" "$B_IS" "$(date -u +%FT%TZ)" > "$OUTDIR/mapping.json"

    PROMPT_FILE="$OUTDIR/prompt.md"
    python3 - "$TEMPLATE" "$QUESTION" "$A_FILE" "$B_FILE" "$CHECKOUT" "$REVISION" "$PROMPT_FILE" <<'PY'
import sys
template, question, a, b, checkout, revision, out = sys.argv[1:8]
read = lambda p: open(p, encoding="utf-8").read().strip()
text = read(template)
for key, value in [("{{QUESTION}}", read(question)), ("{{ANSWER_A}}", read(a)),
                   ("{{ANSWER_B}}", read(b)), ("{{CHECKOUT}}", checkout),
                   ("{{REVISION}}", revision)]:
    text = text.replace(key, value)
open(out, "w", encoding="utf-8").write(text)
PY

    echo "== Blinded. Mapping sealed in $OUTDIR/mapping.json — do not open until the verdict is read. =="
    claude -p "$(cat "$PROMPT_FILE")" \
      --model "$MODEL" \
      --add-dir "$CHECKOUT" \
      --allowedTools "Read" "Grep" "Glob" \
      --disallowedTools "Write" "Edit" "Bash" \
      | tee "$OUTDIR/verdict.md"
    echo
    echo "== Verdict saved to $OUTDIR/verdict.md. Reveal with: $0 reveal $OUTDIR =="
    ;;
  reveal)
    OUTDIR="$2"
    echo "== SEALED MAPPING =="
    cat "$OUTDIR/mapping.json"
    ;;
  *)
    sed -n '2,10p' "$0" >&2
    exit 64
    ;;
esac
