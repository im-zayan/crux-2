# Project Instructions for AI Agents

This file provides instructions and context for AI coding agents working on this project.

`AGENTS.md` is the canonical project brief. Read it fully before changing the harness, Crux engine, evaluation, replay, or public copy.

In particular:

- build a funny, visual demonstration of the capability-policy gap and silent contextual steering in unfamiliar-codebase spelunking;
- use Beads for execution state and `HARNESS.md` as the architectural contract;
- compare Crux on/off within both Codex and Claude Code without turning the demo into a vendor leaderboard;
- show observable actions and interventions, never invented hidden reasoning;
- refer to the motivating private system only as a proprietary ERP system;
- inspect specialist tools, libraries, scaffolds, and prior project capabilities before hand-rolling infrastructure;
- treat KISS and YAGNI as product-scope heuristics, not automatic reasons to reject tooling whose cost will be repaid in the same accelerated session;
- treat early setup conventions as provisional rather than code law.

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


## Build & Test

```bash
npm install
npm run build
python3 -m unittest discover -s tests
```

## Architecture Overview

Python prepares pinned fixtures, runs both agent harnesses, performs Crux retrieval, and normalizes immutable raw streams. The React + Vite app replays sanitized `crux.trace.v1` bundles without requiring live agents, credentials, or source checkouts.

## Conventions & Patterns

- Keep raw run artifacts append-only and ignored until sanitized.
- Keep external repositories under ignored `.workspaces` and the private prior prototype under ignored `.vendor`.
- Keep adapters harness-specific and the normalized event model harness-independent.
- Use native CSS, Phosphor icons, and motivated Motion animation in the replay.
