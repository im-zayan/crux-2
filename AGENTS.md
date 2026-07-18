# Crux 2 — agent guidance

## Mission

Build a funny, visual OpenAI Build Week demo of the **capability–policy gap** in coding agents:

- agents can have a useful specialized tool available;
- they still default to familiar, locally one-shottable actions such as Bash, grep, and broad reads;
- Crux treats that habitual search as revealed intent, adds compact evidence it would not have chosen to retrieve, and still lets the agent's original grep proceed;
- the effect should resemble “precognition” in the demo, while the sober description is **intent-conditioned tool-boundary enrichment** or **silent contextual steering**.

The general use case is spelunking through unfamiliar codebases, especially when the user's vocabulary differs from the names and fields that encode the real behavior. Legacy business systems are the vivid extreme.

## Current Build Week scope

Prioritize a compelling working demo over paper-grade evaluation.

The deadline-mode implementation narrowed the planned two-repository/eight-run
matrix to one hard public repository plus a tiny qualification fixture:

- **Archaeological:** [Apache OFBiz](https://github.com/apache/ofbiz-framework), pinned to `2bc6eefafc91857d2de72c968e1b197790f5451d`.

Primary question:

> When an order is fully or partially cancelled, what changes happen to order state, stock reservations, totals, payments, history, and notifications? Cite the exact implementation points for each claim. Distinguish direct logic from effects caused by state-machine callbacks, event handlers, declarative service rules, or other indirect mechanisms. If a subsystem is not changed automatically, say so explicitly.

The primary artifact is OFBiz through Codex native and Codex + Crux (FTS) across
a Codex capability gradient: 5.6 Sol high, 5.6 Luna low, and 5.3 Codex Spark
low. Local Qwen remains an exploratory side result. Claude authentication,
Vendure breadth, and hosted third-party inference were cut.

Rerun only broken, interrupted, or obviously anomalous traces.

Record:

1. whether the important conclusion is correct;
2. whether cited files actually support it;
3. tool-call count;
4. wall time.

One small private counterfactual change is optional as a contamination smell test. Do not build a comprehensive metamorphic evaluation unless the user explicitly expands scope.

## Demo principles

- The public side-by-side is theatre backed by sane evidence, not a vendor leaderboard.
- Compare Crux on/off primarily within each harness; do not claim Codex beats Claude Code or vice versa.
- Do not deliberately cripple the baseline agent.
- The comedy comes from recognizable behavior: an unused specialist tool while the agent builds increasingly elaborate shell commands.
- Show observable tool calls, returned context, evidence, revisions, and conclusions. Never present hidden chain-of-thought as ground truth.
- Keep a pre-recorded replay path so the live demo cannot fail because of latency or model variance.
- Make every Crux insertion visible in the replay, even if it is invisible to the live agent.

## Claim discipline

Safe working claim:

> Crux meets agents where their policy already goes, then bends the familiar trajectory toward evidence they would not have chosen to retrieve.

Treat these as hypotheses, not established facts:

- RLHF specifically causes the preference for one-shot Bash solutions;
- models experience human-like priming, fluency, awareness, or precognition;
- correct context is subjectively invisible because it has low surprisal;
- Crux universally improves accuracy or token efficiency.

Use **capability–policy gap**, **one-shotability prior**, **intent-conditioned search enrichment**, **silent contextual steering**, and **semantic distance** as the current vocabulary.

## Product shape

Do not assume Crux must initially be a plugin. Keep the core harness-independent:

- observe prompts, tool calls, and results;
- estimate the current information need from observable trajectory state;
- retrieve compact supporting and contradicting evidence;
- insert evidence at a boundary the agent already selected;
- record interventions for replay and comparison.

Hooks in Codex or Claude Code are delivery mechanisms, not the thesis.

## Accelerated-development discipline

Assume this project will feel the consequences of today's setup choices within the same working session. AI-assisted development compresses the old gap between a shortcut and its maintenance cost from weeks into minutes.

- Before hand-rolling infrastructure, search for and inspect the specialist tool, library, scaffold, or existing project capability. Do not dismiss it from memory or because the first version appears broader than the immediate task.
- Apply KISS and YAGNI to product surface area, not automatically to tooling. A small product can justify strong planning, tracing, testing, and generation tools when the feedback cycle is this fast.
- Prefer an existing capability when it removes a class of work or preserves structured state. Prefer custom code when the existing option has been checked and its accidental complexity exceeds the recurring work it replaces.
- Treat setup conventions as provisional decisions, not code law. Re-evaluate them when the project crosses a new phase or when the same friction appears twice.
- Remember that the agent creating a shortcut is likely to be the agent debugging and extending it a few minutes later. Optimize for the whole session, not the next tool call.
- This rule is part of the Crux thesis: tool availability does not guarantee tool selection. Make tool discovery and explicit capability checks part of the workflow.
- Commit in atomic, reviewable units. After each logical checkpoint, have fresh Terra-high reviewers inspect the fixed commit range along separate Standards and Spec axes. The builder's own validation is necessary but is not the review.
- Keep deadline-mode review adversarial but material: prioritize incorrect claims, broken replay contracts, privacy leaks, irreproducible runs, and demo failures; skip taste-only nitpicks that do not change the outcome.

## Working documents

- `HARNESS.md` — backward design from the final replay to artifacts, events, adapters, hooks, fixtures, and scoring.
- `PAPER_BRIEF.md` — concept, demo narrative, hypotheses, and longer-term experimental framing.
- `BENCHMARK_PLAN.md` — actual deadline-mode matrix, original eight-run plan, and optional future controls.
- `research/behavioral-foundations.md` — primary-source support and caveats.

Update these documents as decisions change. Keep the lean Build Week plan at the top of `BENCHMARK_PLAN.md`; preserve larger ideas as future work rather than allowing them to block implementation.

## Repository hygiene

- Pin external repository commits for reproducibility.
- Do not vendor or modify third-party source in this repo unless necessary.
- Vendure is GPLv3; prefer cloning it during setup rather than redistributing a modified snapshot.
- OFBiz is Apache-2.0.
- Never commit credentials, model tokens, private traces, or proprietary ERP data.
- Synthetic examples may preserve real architectural pathologies but must not expose company data.

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:6cd5cc61 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/SYNC_CONCEPTS.md for details and anti-patterns.

## Agent Context Profiles

The managed Beads block is task-tracking guidance, not permission to override repository, user, or orchestrator instructions.

- **Conservative (default)**: Use `bd` for task tracking. Do not run git commits, git pushes, or Dolt remote sync unless explicitly asked. At handoff, report changed files, validation, and suggested next commands.
- **Minimal**: Keep tool instruction files as pointers to `bd prime`; use the same conservative git policy unless active instructions say otherwise.
- **Team-maintainer**: Only when the repository explicitly opts in, agents may close beads, run quality gates, commit, and push as part of session close. A current "do not commit" or "do not push" instruction still wins.

## Session Completion

This protocol applies when ending a Beads implementation workflow. It is subordinate to explicit user, repository, and orchestrator instructions.

1. **File issues for remaining work** - Create beads for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **Handle git/sync by active profile**:
   ```bash
   # Conservative/minimal/default: report status and proposed commands; wait for approval.
   git status

   # Team-maintainer opt-in only, unless current instructions forbid it:
   git pull --rebase
   git push
   git status
   ```
5. **Hand off** - Summarize changes, validation, issue status, and any blocked sync/commit/push step

**Critical rules:**
- Explicit user or orchestrator instructions override this Beads block.
- Do not commit or push without clear authority from the active profile or the current user request.
- If a required sync or push is blocked, stop and report the exact command and error.
<!-- END BEADS INTEGRATION -->

<!-- BEGIN BEADS CODEX SETUP: generated by bd setup codex -->
## Beads Issue Tracker

Use Beads (`bd`) for durable task tracking in repositories that include it. Use the `beads` skill at `.agents/skills/beads/SKILL.md` (project install) or `~/.agents/skills/beads/SKILL.md` (global install) for Beads workflow guidance, then use the `bd` CLI for issue operations.

### Quick Reference

```bash
bd ready                # Find available work
bd show <id>            # View issue details
bd update <id> --claim  # Claim work
bd close <id>           # Complete work
bd prime                # Refresh Beads context
```

### Rules

- Use `bd` for all task tracking; do not create markdown TODO lists.
- Run `bd prime` when Beads context is missing or stale. Codex 0.129.0+ can load Beads context automatically through native hooks; use `/hooks` to inspect or toggle them.
- Keep persistent project memory in Beads via `bd remember`; do not create ad hoc memory files.

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/SYNC_CONCEPTS.md for details and anti-patterns.
<!-- END BEADS CODEX SETUP -->
