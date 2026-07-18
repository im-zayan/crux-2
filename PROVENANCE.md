# Project provenance

Crux 2 is a new Build Week adaptation of prior work. It should not be presented as a greenfield idea produced entirely during this build.

## Prior work

The original Crux prototype already established the central observation:

- coding agents repeatedly chose familiar search and shell actions even when better specialist tools were available;
- lifecycle hooks could intercept those habitual actions;
- semantic, structural, and dependency evidence could be attached at the tool boundary;
- agents often incorporated the additional evidence without explicitly noticing or crediting the intervention;
- early benchmark harnesses attempted to compare native and enriched behavior;
- a large proprietary ERP investigation supplied the motivating example of business semantics hidden across misleading fields, reports, XML, database structures, and operational conventions.

The prior repository is retained in an untracked local archive outside this public project. Its machine-specific filesystem location is intentionally omitted.

Its notable artifacts include:

- `hooks/` and `lib/` - the working Claude Code hook implementation;
- `docs/paper/paper-spec.md` - the original tool-boundary priming thesis;
- `bench/` - early benchmark machinery and traces;
- `scripts/make_video.py` - the scripted original launch trailer;
- `demo.mp4`, `demov22.mp4`, `demov32.mp4`, `demov3.mp4`, and `demov3222.mp4` - rendered trailer iterations.

For implementation reference, a deliberately reduced copy also exists at ignored `.vendor/crux-v1`. It is not part of this repository's Git history or deliverable. The copy excludes:

- the original `.git` history and nested vendor repositories;
- environment and benchmark-secret files;
- raw benchmark runs, caches, indexes, and generated databases;
- data exports and line-oriented trace dumps;
- rendered video binaries;
- external vendored dependencies.

The reduced copy is about 392 KB and contains the hook scripts, Python libraries, tests, paper specification, assets, and trailer generator. This private local reference may still contain proprietary vocabulary in source or tests; nothing should be moved from it into public artifacts without review.

## Reusable prior design

The old code confirms that the prototype was substantially more than a semantic-search wrapper. Useful contracts to preserve or consciously simplify include:

- one native hook response envelope using `hookSpecificOutput` and `additionalContext`;
- separate handlers for Grep, Read, Glob, Bash, agent delegation, session start, and post-edit events;
- literal, structural, dependency-graph, and semantic enrichment paths;
- bounded result formatting, output spilling, timeouts, deduplication, and search locks;
- intent-aware large-file roadmaps rather than unconditional full reads;
- background indexing and post-edit invalidation;
- intervention logging that can now become the normalized replay trace.

The Build Week harness intentionally begins with a narrower Bash boundary and a smaller local index, but that is a qualification strategy rather than a claim that the earlier machinery was unnecessary.

The prior benchmark history also contained a custom Harbor adapter for Claude Code. After checking current Harbor 0.19 rather than assuming that work was obsolete, Crux 2 adopted Harbor as the shared Codex/Claude execution substrate and retained its own normalizer and replay contract.

The trailer script credits Claude Opus 4.6 in its final frame. Human recollection places the creative work around the Opus 4.5 era, so public provenance should simply say **Claude Opus** unless the exact model/version is independently verified from session records.

## What this build adds

Crux 2 reframes and rebuilds the idea for current Codex and Claude Code:

- a harness-independent enrichment core rather than a Claude-only plugin identity;
- comparable native and Crux-enabled runs in both harnesses;
- public repository examples that generalize the proprietary ERP lesson without naming or exposing the source system;
- a shared trace format and side-by-side causal replay;
- an explicit capability-policy-gap and one-shotability framing;
- a transparent build log showing how Codex was used to plan and execute the adaptation.

## Public wording

Use **a proprietary ERP system** when referring to the motivating business-system investigation. Do not name the system or company.

Do not imply that Codex originated the project. The accurate story is:

> A prior prototype and a difficult proprietary-system investigation supplied the observation and raw material. During Build Week, Codex helped turn that work into a generalized experiment, cross-harness implementation, and interactive visual demonstration.
