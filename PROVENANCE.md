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

The Build Week harness intentionally begins with grep intent at Bash and native-search boundaries rather than the earlier multi-tool classifier, but that is a qualification strategy rather than a claim that the earlier machinery was unnecessary.

The prior benchmark history also contained a custom Harbor adapter for Claude Code. After checking current Harbor 0.19 rather than assuming that work was obsolete, Crux 2 adopted Harbor as the execution substrate and retained its own normalizer and replay contract. Claude authentication was later cut from the Build Week critical path; no Claude result is implied by this repo.

The trailer script credits Claude Opus 4.6 in its final frame. Human recollection places the creative work around the Opus 4.5 era, so public provenance should simply say **Claude Opus** unless the exact model/version is independently verified from session records.

## What this build adds

Crux 2 reframes and rebuilds the idea for current coding-agent harnesses:

- a harness-independent enrichment core rather than a Claude-only plugin identity;
- matched native and Crux-enabled Codex runs, an exploratory local Qwen condition, and an OpenCode plugin/SDK lane;
- public repository examples that generalize the proprietary ERP lesson without naming or exposing the source system;
- a shared trace format and side-by-side causal replay;
- an explicit capability-policy-gap and one-shotability framing;
- a transparent build log showing how Codex was used to plan and execute the adaptation.

## Retrieval implementation provenance

The active runtime is this repository's `crux/` package. Ignored
`.vendor/crux-v1/` remains reference-only.

The optional semantic path installs Zayan's ChunkHound fork at commit
`7535fac543bee0bc27594f68392ebdc12ed56905` directly from the old project's
vendor checkout. Its `chunks.db` is DuckDB, not SQLite. The adapter binds the
index to the exact repository revision. The completed OFBiz semantic index uses
Voyage `voyage-4-large` embeddings plus `rerank-2.5`. An earlier local Ollama
attempt was interrupted and receives no performance or quality claim.

That semantic path is host-only in this build. Harbor's “Crux on” trials use the
small in-container FTS index; they must never be described as ChunkHound-enriched.
One full OpenCode semantic-fast run proved the bridge end to end at the pinned
OFBiz revision: 14/14 eligible greps received 41 `chunkhound-host` leads with no
retrieval errors or FTS fallback.
The interrupted two-minute OFBiz indexing attempt produced partial database/WAL
artifacts and is not evidence that ChunkHound is broken or slow.

## Offline judgment receipts

The public verdict is an independent evidence review, not a blinded model score.
Its decisive fossil-versus-live-path checks were reproduced locally against the
pinned checkout and recorded in
`demo/fixtures/ofbiz-judgment/receipts.json`. The fixture preserves commands,
results, source locations, revision, and SHA-256 checksums without requiring the
repository or GitHub during the presentation.

## Public wording

Use **a proprietary ERP system** when referring to the motivating business-system investigation. Do not name the system or company.

Do not imply that Codex originated the project. The accurate story is:

> A prior prototype and a difficult proprietary-system investigation supplied the observation and raw material. During Build Week, Codex helped turn that work into a generalized experiment, cross-harness implementation, and interactive visual demonstration.
