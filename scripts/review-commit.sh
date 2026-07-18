#!/usr/bin/env bash
set -euo pipefail

commit="${1:-HEAD}"
resolved="$(git rev-parse --verify "${commit}^{commit}")"
short="$(git rev-parse --short "$resolved")"
output_dir="reviews/$short"
mkdir -p "$output_dir"

standards_prompt='Adversarial but fast Standards review. Inspect only the requested commit. Read AGENTS.md and CLAUDE.md. Report material correctness, safety, privacy, reproducibility, maintainability, and demo-risk issues with exact file and line evidence. Apply code-smell judgement, but skip formatting and taste nitpicks that do not change outcomes. Do not edit files. Under 400 words.'
spec_prompt='Adversarial but fast Spec review. Inspect only the requested commit against HARNESS.md, PAPER_BRIEF.md, BENCHMARK_PLAN.md, PROVENANCE.md, and Beads issue context. Report missing or incorrect requirements, scope creep that creates deadline risk, and claims unsupported by observable artifacts. Do not edit files. Under 400 words.'

codex exec review \
  --commit "$resolved" \
  --model gpt-5.6-terra \
  -c model_reasoning_effort=high \
  --ephemeral \
  --output-last-message "$output_dir/standards.md" \
  "$standards_prompt" &
standards_pid=$!

codex exec review \
  --commit "$resolved" \
  --model gpt-5.6-terra \
  -c model_reasoning_effort=high \
  --ephemeral \
  --output-last-message "$output_dir/spec.md" \
  "$spec_prompt" &
spec_pid=$!

standards_status=0
spec_status=0
wait "$standards_pid" || standards_status=$?
wait "$spec_pid" || spec_status=$?

printf 'Standards: %s\nSpec: %s\nOutput: %s\n' "$standards_status" "$spec_status" "$output_dir"
test "$standards_status" -eq 0
test "$spec_status" -eq 0
