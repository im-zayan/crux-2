# Harness design

This document designs the experiment backward from the thing a Build Week judge should be able to see. The harness is not a collection of runner scripts. It is an evidence pipeline whose final product is a deterministic, inspectable replay.

## 1. Target audience experience

The complete design below is the post-demo replay contract. Deadline mode ships
a smaller, explicitly labelled **curated trace-backed summary** of one OpenCode
pair. It shows six selected observable moments and aggregate injection counts;
it is not represented as the complete event stream.

A judge chooses a repository and a harness, then compares Crux off and Crux on in two synchronized lanes.

They can:

- play, pause, step, and scrub the run;
- see observable agent actions without invented chain-of-thought;
- notice when a specialist capability was available but the agent chose Bash, grep, or broad reads;
- reveal each Crux intervention at the exact familiar tool boundary where it arrived;
- inspect the files and excerpts supporting a conclusion;
- compare wall time, tool calls, citation support, and a short correctness note;
- switch between the legible and archaeological repositories;
- zoom out at the end to the compressed human-steering and Codex-management build log.

The default show path is prerecorded. Live execution is an optional flourish, not a dependency of the presentation.

## 2. Canonical replay contract

The replay UI consumes only a portable experiment bundle. It must not need a Codex process, Claude Code process, repository checkout, API credential, or Crux index.

```text
runs/<experiment-id>/
  experiment.json
  runs/
    <run-id>/
      manifest.json
      events.jsonl
      final.md
      score.json
  excerpts/
    <content-hash>.txt
```

`experiment.json` names the paired runs, repositories, task, pins, public labels, and presentation order. `events.jsonl` is the only timeline input. Evidence excerpts are content-addressed so duplicate snippets across runs are stored once and the UI never reads arbitrary source paths.

The checked-in demo may contain a sanitized bundle under `demo/fixtures`. Raw run directories stay ignored until they have been reviewed for credentials, proprietary data, local paths, and accidental prompt leakage.

The OpenCode show fixture at
`demo/fixtures/opencode-ofbiz-semantic-pair.json` is a separate aggregate summary
contract. The UI must call it curated/representative and must not imply that its
six moments expose all 14 interventions. Existing normalized Harbor/Codex
fixtures continue to use the canonical contract above.

## 3. Normalized event model

Every native stream is converted into a small versioned vocabulary:

- `run.started`: harness, model label, condition, repository pin, task hash, and clock origin;
- `capability.available`: a relevant hook, tool, or enrichment capability the harness exposed;
- `prompt.submitted`: the shared public task, stored once by hash when possible;
- `tool.called`: observable tool name and sanitized arguments;
- `tool.returned`: duration, status, and a bounded result summary;
- `crux.intervened`: trigger boundary, query derived from observable state, evidence references, and inserted token estimate;
- `evidence.observed`: file, line span, excerpt hash, and whether it came from native exploration or Crux;
- `agent.message`: visible progress or answer text supplied by the harness;
- `answer.final`: final response and cited locations;
- `score.recorded`: one of the four lean measures plus scorer notes;
- `run.finished`: total duration, exit state, and anomaly flags.

Minimal envelope:

```json
{
  "schema": "crux.trace.v1",
  "runId": "vendure-codex-on-01",
  "seq": 17,
  "atMs": 12842,
  "type": "crux.intervened",
  "source": "crux-hook",
  "payload": {},
  "rawRef": "hook.jsonl:9"
}
```

Sequence number is authoritative; `atMs` is for animation. Raw references make normalization auditable. Payloads are type-specific and must be bounded before reaching the browser.

## 4. Raw run contract

Each invocation writes to a new immutable run directory:

```text
runs/raw/<run-id>/
  manifest.json
  stdout.jsonl
  stderr.log
  hooks.jsonl
  final.md
  process.json
```

The manifest is written before launch and finalized after exit. It records:

- harness and CLI version;
- model label reported by the harness;
- Crux condition and adapter version;
- repository URL, exact commit, and clean-worktree assertion;
- prompt SHA-256 and task version;
- command shape with secrets and user-specific paths redacted;
- start/end timestamps, timeout, exit code, and interruption reason;
- hashes of every raw artifact.

Raw output is append-only. Reruns receive new IDs; nothing overwrites a prior trace.

## 5. Harness adapter contract

Codex, OpenCode, and Claude Code differ in flags, streams, and hook configuration. Those differences live behind adapters rather than leaking into scoring or replay.

Harbor 0.19 is the execution substrate. It already supplies isolated Docker trials, native Codex and Claude Code adapters, version pinning, raw stream and session capture, ATIF trajectories, timing, retries, and artifact collection. Crux adds two thin subclasses that seed the hook configuration and index; it does not reimplement process orchestration.

Harbor and the Crux subclasses collectively implement the equivalent of:

```text
qualify()        prove CLI, version, JSON stream, and hook support
prepare(run)     produce isolated settings, environment, and command
launch(run)      stream stdout, stderr, and hook events to raw artifacts
normalize(run)   map native records into crux.trace.v1
finalize(run)    hash artifacts and mark anomalies
```

All conditions use the same prompt, repository pin, timeout, sandbox posture, and allowed native tools. Crux adds only the vetted hook configuration and declared index pointer. At a grep boundary it extracts the actual pattern rather than treating the whole Bash program as intent. A successful retrieval adds compact evidence while the agent's original grep still runs. A timeout, error, or empty result is recorded externally and returns no hook context; a materially affected semantic trial is anomalous and must not be silently relabeled or substituted with FTS.

Qualification is a separate fast fixture. We prove stream parsing and hooks on a tiny repository before spending time or tokens on Vendure or OFBiz.

OpenCode uses a project-local plugin and the official SDK. One process owns one
condition, creates a typed session, captures message/tool parts, and exits. The
plugin covers both Bash `rg`/`grep` before execution and OpenCode's built-in
`grep` after execution; the agent does not receive a new specialist tool to
remember.

## 6. Crux boundary

The Build Week adapter meets the policy where it already goes. Codex uses `PreToolUse` for Bash. OpenCode covers both Bash and its native grep because its live OFBiz trace showed that Luna preferred the built-in search tool for all 15 searches. Read and glob remain out of scope.

On each eligible call, Crux:

1. derives a compact retrieval query from the public task and observable tool arguments;
2. retrieves a small set of supporting and contradicting source excerpts;
3. injects bounded additional context through the native hook response;
4. emits the full intervention record to `hooks.jsonl`;
5. returns quickly enough that the hook does not become the story.

The agent is not required to name or consciously invoke Crux. A complete replay
is required to disclose every insertion. A curated summary instead discloses the
total insertion count and labels displayed excerpts as representative.

## 7. Repository fixtures

External repositories are cloned on demand into ignored `.workspaces`, then checked out at the commits in `bench/repos.json`.

Before each run the harness verifies:

- `HEAD` equals the pin;
- tracked files are clean;
- the agent receives a disposable worktree or read-only sandbox;
- Crux indexes live outside the source fixture;
- the shared question is byte-identical across paired conditions.

Vendure and OFBiz remain external clones because of size, licensing, and reproducibility. The original Crux prototype is different: it is copied into ignored `.vendor/crux-v1` only as a private local reference, with secrets, git history, bulky runs, video binaries, and proprietary exports excluded.

The reduced reference copy has been verified as ignored by Git and is about 392 KB, down from a 3.1 GB working repository dominated by history, caches, cloned benchmark fixtures, databases, and rendered videos.

## 8. Experiment matrix

The deadline-mode artifact is a matched OFBiz Codex pair plus exploratory local
Qwen runs. The eight-run matrix below is the preserved breadth plan, not the
current acceptance gate.

The original breadth plan was eight runs:

| Repository | Harness | Crux off | Crux on |
| --- | --- | --- | --- |
| Vendure | Codex | 1 | 1 |
| Vendure | Claude Code | 1 | 1 |
| OFBiz | Codex | 1 | 1 |
| OFBiz | Claude Code | 1 | 1 |

Only broken, interrupted, or obviously anomalous runs are repeated. A rerun never silently replaces the original. One private counterfactual may be used as a contamination smell test if time permits.

## 9. Lean scoring

The harness computes what it can reliably observe and leaves semantic judgment explicit:

1. **Conclusion note:** correct, mixed, or incorrect, with one sentence of rationale.
2. **Citation support:** supported claims divided by checked claims, with exact source locations.
3. **Tool calls:** count from normalized `tool.called` events.
4. **Wall time:** monotonic process duration, excluding repository setup and indexing.

Unsupported correctness is recorded separately from evidence-backed correctness. This is a hackathon comparison, not a vendor leaderboard or paper-grade benchmark.

## 10. Failure and anomaly policy

A run is visibly flagged when it times out, crashes, loses its hook, mutates the fixture, produces an unparsable stream, or returns no final answer. The UI can replay partial traces.

The harness never repairs a raw trace by hand. Normalizer fixes create a new normalized bundle from the same immutable raw input. Curated presentation annotations live in `score.json` and remain distinguishable from model output.

## 11. Stack decision

Better Fullstack's MCP was consulted rather than guessing from the visual builder. Its guidance, schema, compatibility check, and dry-run planner validated:

- TypeScript;
- React + Vite;
- native CSS;
- Vitest;
- Motion;
- npm;
- no backend, runtime, API, database, ORM, auth, or deployment integration.

The dry run produced a 37-file monorepo-shaped shell for this frontend-only case. We retain the validated technology choices but keep the existing smaller Vite seed. Phosphor is added directly because the MCP exposes it only through a shadcn configuration, and pulling in shadcn solely for icons would add unrelated surface area.

This is not a blanket preference for hand-rolling. The harness must inspect existing tools before custom implementation, and it should adopt them when they remove recurring work or preserve structured state. Beads is the first example: it replaces the hand-maintained execution plan with a durable dependency graph.

## 12. Build order implied by the contract

Walking forward again, the critical path is:

1. finish this contract and quarantine the prior prototype;
2. qualify both native streams and hook shapes on a tiny fixture;
3. implement immutable raw capture and the shared adapter interface;
4. adapt the Crux retrieval engine and intervention trace;
5. normalize both native streams into one event model;
6. build the replay against a small synthetic-but-honest fixture;
7. run and score the eight primary trials;
8. swap real bundles into the replay, add the prerecorded fallback, and rehearse the reveal.

Beads is the source of truth for status and dependencies. This document is the architectural contract, not a second task list.
