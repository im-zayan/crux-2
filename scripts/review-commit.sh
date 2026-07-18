#!/usr/bin/env bash
set -euo pipefail

commit="${1:-HEAD}"
resolved="$(git rev-parse --verify "${commit}^{commit}")"
short="$(git rev-parse --short "$resolved")"
attempt="$(date -u +%Y%m%dT%H%M%SZ)-$$"
repo_root="$(git rev-parse --show-toplevel)"
output_dir="$repo_root/reviews/$short/$attempt"
temp_parent="$(mktemp -d "${TMPDIR:-/tmp}/crux-review.XXXXXX")"
review_tree="$temp_parent/worktree"
mkdir -p "$output_dir"
git worktree add --quiet --detach "$review_tree" "$resolved"

cleanup() {
  git -C "$repo_root" worktree remove --force "$review_tree" >/dev/null 2>&1 || true
  rmdir "$temp_parent" >/dev/null 2>&1 || true
}
trap cleanup EXIT

standards_prompt="Adversarial but fast Standards review. Inspect only commit $resolved using git show and git diff against its parent. Read AGENTS.md and CLAUDE.md. Report material correctness, safety, privacy, reproducibility, maintainability, and demo-risk issues with exact file and line evidence. Apply code-smell judgement, but skip formatting and taste nitpicks that do not change outcomes. Do not edit files. Under 400 words."
spec_prompt="Adversarial but fast Spec review. Inspect only commit $resolved using git show and git diff against its parent. Review it against HARNESS.md, PAPER_BRIEF.md, BENCHMARK_PLAN.md, PROVENANCE.md, and Beads issue context. Report missing or incorrect requirements, scope creep that creates deadline risk, and claims unsupported by observable artifacts. Do not edit files. Under 400 words."

{
  printf 'commit=%s\nparent=%s\nattempt=%s\n' "$resolved" "$(git rev-parse "$resolved^")" "$attempt"
  printf 'codex=%s\nmodel=gpt-5.6-terra\nreasoning_effort=high\n' "$(codex --version)"
  printf 'standards_prompt=%s\nspec_prompt=%s\n' "$standards_prompt" "$spec_prompt"
} > "$output_dir/invocation.txt"

codex exec \
  --cd "$review_tree" \
  --model gpt-5.6-terra \
  -c model_reasoning_effort=high \
  --sandbox read-only \
  --ephemeral \
  --output-last-message "$output_dir/standards.md" \
  "$standards_prompt" &
standards_pid=$!

codex exec \
  --cd "$review_tree" \
  --model gpt-5.6-terra \
  -c model_reasoning_effort=high \
  --sandbox read-only \
  --ephemeral \
  --output-last-message "$output_dir/spec.md" \
  "$spec_prompt" &
spec_pid=$!

standards_status=0
spec_status=0
wait "$standards_pid" || standards_status=$?
wait "$spec_pid" || spec_status=$?

printf 'Standards: %s\nSpec: %s\nOutput: %s\n' "$standards_status" "$spec_status" "$output_dir"
printf 'standards_status=%s\nspec_status=%s\n' "$standards_status" "$spec_status" >> "$output_dir/invocation.txt"
test "$standards_status" -eq 0
test "$spec_status" -eq 0
