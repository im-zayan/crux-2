<h1 align="center">crux</h1>

<p align="center"><strong>Meet the coding agent at the tool boundary.</strong></p>

<p align="center"><em>The agent reaches for grep. Crux preserves the grep, reads the intent in its pattern,<br>and returns compact evidence the agent would not have chosen to retrieve.</em></p>

<p align="center">
  <img src="https://img.shields.io/badge/status-Build%20Week%20demo-d8ff40" alt="Build Week demo">
  <img src="https://img.shields.io/badge/replay-offline%20%26%20trace--backed-11130f" alt="Offline trace-backed replay">
  <img src="https://img.shields.io/badge/evidence-Apache%20OFBiz-D22128" alt="Apache OFBiz evidence">
</p>

<p align="center">
  <a href="#the-idea">The idea</a> ·
  <a href="#run-the-demo">Run the demo</a> ·
  <a href="#what-shipped">What shipped</a> ·
  <a href="#results">Results</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#evidence-pipeline">Evidence</a>
</p>

---

Crux is a Build Week experiment about the **capability–policy gap** in coding
agents. Agents can have specialist retrieval available and still default to a
familiar, locally one-shottable action such as Bash or grep. Crux does not ask
the model to remember another tool. It meets the existing habit and enriches the
result at the same boundary.

The stage version is funny on purpose. The underlying claim is deliberately
plain:

> Crux meets agents where their policy already goes, then bends the familiar
> trajectory toward evidence they would not have chosen to retrieve.

The shipped artifact is three things at once:

1. a trace-backed experiment on a pinned, difficult public codebase;
2. a deterministic replay that does not depend on live models, credentials,
   indexes, or source checkouts;
3. a transparent meta-demo of how sparse human steering became the harness,
   evidence pipeline, visual story, rejected runs, and external review.

This is **high leverage, not autonomous invention**. A prior Crux prototype and
a difficult investigation in a proprietary ERP system supplied the core
observation. Build Week generalized it, rebuilt the harness, ran new conditions,
and made the interventions and failures observable.

## Run the demo

The web demo only needs Node and npm:

```bash
npm ci
npm run dev
```

Open the printed local URL, then:

1. play the six-moment native/semantic summary;
2. inspect the fossil-versus-live-path receipt;
3. read the commissioned external-review dossier;
4. reveal the **19-beat timed build trace**.

The replay is fixture-backed. It will work without model access, an OFBiz
checkout, ChunkHound, Harbor, or OpenCode.

For the deterministic 90-second video cut, open
[`submission/crux-fossil-first-90s.mp4`](submission/crux-fossil-first-90s.mp4).
The live narration and fallback sequence are in
[`submission/LIVE_DEMO_SCRIPT.md`](submission/LIVE_DEMO_SCRIPT.md).

### Validate the repository

```bash
npm run build
python3 -m unittest discover -s tests -v
```

## The idea

An unfamiliar business question rarely shares vocabulary with the code that
implements it. In Apache OFBiz, order cancellation crosses Java, service XML,
service event-condition-action rules, Groovy, MiniLang, inventory reservation,
payment, status, and notification paths. A broad grep returns many plausible
stories. Some are fossils.

Crux treats the ordinary search pattern as an **intent probe**:

- `cancelOrder|ORDER_CANCELLED` says what the agent currently believes matters;
- the original search still runs;
- the declared retriever returns a bounded set of supporting and contradicting
  source leads;
- the evidence arrives through the tool boundary the agent already selected;
- every intervention, failure, source, and retrieval mode is recorded for
  replay.

The current vocabulary is **intent-conditioned tool-boundary enrichment** or
**silent contextual steering**. “Precognition” is the demo metaphor, not a
mechanistic claim about model experience.

## What shipped

- **Interactive replay:** a React/Vite interface comparing native and semantic
  OpenCode traces, including representative interventions and aggregate counts.
- **Receipt surface:** pinned source evidence showing where native documented a
  dead XPDL path and where semantic retrieval surfaced live executable code.
- **External-review dossier:** the Fable findings, judge-of-judges correction,
  process-integrity failures, steering analysis, scorecard, and limitations.
- **Timed build trace:** 19 substantial beats from scope through rejected runs
  and external review. Exact BST ranges come from recorded artifacts;
  decision-only beats use explicitly labeled bounded windows.
- **OpenCode adapter:** a project-local plugin covering ordinary grep-like Bash
  commands and OpenCode's built-in grep while preserving the original action.
- **Retrieval core:** query parsing, bounded FTS, revision-bound semantic bridge,
  source sanitization, and explicit no-fallback condition handling.
- **Evidence harness:** Harbor fixtures, typed OpenCode captures, normalization,
  citation checking, anomaly quarantine, and portable sanitized bundles.
- **Recorded fallback:** a deterministic video and script so stage latency or
  model variance cannot sink the presentation.

## Results

All public repository runs use Apache OFBiz pinned to
`2bc6eefafc91857d2de72c968e1b197790f5451d`. This is hackathon evidence: one
task and one run per condition, not a vendor leaderboard or a universal uplift
claim.

### Codex capability ladder — native versus Crux FTS

| Model | Native | Crux FTS | Evidence-backed read |
| --- | ---: | ---: | --- |
| 5.6 Sol high | 23 tools · 293.2s | 30 tools · 450.6s | Rubric tie. FTS added valid detail at a large efficiency cost. |
| 5.6 Luna low | 8 tools · 64.6s | 9 tools · 100.8s | Native had stronger citation precision. |
| 5.3 Spark low | 80 tools · 136.3s | 71 tools · 193.8s | Native was stronger on correctness despite using more tools. |

The strongest frontier result is intentionally unflattering: Crux over-helped
Sol. More context was not automatically better.

### OpenCode semantic pair

| Condition | Tool calls | Agent time | Retrieval trace |
| --- | ---: | ---: | --- |
| Luna Fast native | 51 | 166.3s | Native tools only |
| Luna Fast + Crux semantic | 41 | 161.7s | 14/14 eligible greps enriched · 41 leads · 0 retrieval errors · 0 fallback |

The semantic answer found the live full-cancellation orchestrator that native
omitted. It also retained two wording defects. This is **better coverage, still
imperfect**, from one observed pair; it is not causal proof of a speed or
accuracy improvement.

### Local Qwen counterfactual

On the tiny qualification fixture, one disclosed evidence block moved local
Qwen away from an unsupported “no stock release” inference and toward the
implementation behind the declarative rule. Because the fixture omits the
service runner, this is a changed cross-layer reading—not proof of runtime
semantics and not “frontier performance for free.”

## The mechanically checkable difference

The native OpenCode answer confidently treated
`applications/order/servicedef/orderProcessXPDL.xml` as the full-cancellation
workflow. At the pinned revision:

- the registered service-engine configuration contains no XPDL/workflow engine;
- repository-wide search finds no references to `orderProcessXPDL` outside the
  file;
- the local XPDL DTD mapping is commented out.

The semantic intervention's first relevant lead was the live path:

```text
CheckOutHelper.java:L1261
  → OrderChangeHelper.cancelOrder
  → direct status change
  → direct inventory-reservation cancellation
  → direct payment-authorization release
  → additional indirect ECA effects
```

The commands, pinned source locations, results, and hashes live in
[`demo/fixtures/ofbiz-judgment/receipts.json`](demo/fixtures/ofbiz-judgment/receipts.json).
The external review's checksummed ground-truth bundle lives in
[`reviews/fable-meta-review/groundtruth/MANIFEST.md`](reviews/fable-meta-review/groundtruth/MANIFEST.md).

## How it works

```text
                     observable agent trajectory
                                │
                                ▼
Agent ──reaches for──▶ Bash grep / built-in grep
                                │
               original search remains intact
                                │
                    pattern + public task
                                ▼
                    ┌─────────────────────┐
                    │        Crux         │
                    │ parse current intent│
                    │ select named mode   │
                    │ retrieve bounded    │
                    │ sanitize + trace    │
                    └──────────┬──────────┘
                               │
                    compact source evidence
                               │
                               ▼
              same tool boundary, richer result
```

### Named retrieval conditions

Crux does not silently swap algorithms:

| Condition | Retriever | Public meaning |
| --- | --- | --- |
| **Native** | none | The agent receives its normal tools and results. |
| **Crux FTS** | project-local SQLite FTS | Small in-container lexical enrichment used by Harbor trials. |
| **Crux semantic** | revision-bound ChunkHound bridge | Host semantic retrieval used by the recorded OpenCode pair. |

Timeout, error, or empty semantic retrieval is traced as such. It does not
silently fall back to FTS. Captures with zero insertion or material retrieval
failure are retained under explicit rejected filenames rather than promoted as
uplift evidence.

### Current boundary scope

The Build Week adapter intentionally covers only:

- OpenCode's built-in `grep`;
- conservatively parsed `grep`, `rg`, and `git grep` Bash commands.

`Read`, `Glob`, `find`, `sed`, `cat`, destructive-command blocking, dependency
graphs, AST classification, and subagent-brevity injection belonged to the
earlier prototype or remain future product work. They are not claimed by the
current experiment.

## What changed from the earlier prototype

The attached old README described a broad Claude Code plugin. This repository
keeps its strongest insight and changes the product shape:

| Earlier prototype | Build Week adaptation |
| --- | --- |
| Claude Code plugin as the product | Harness-independent enrichment core; OpenCode and Codex/Harbor are delivery mechanisms |
| Grep, Read, Glob, Bash, and Agent policies | One deliberately narrow, testable grep boundary |
| Classified AST/semantic/complex/literal routing | Explicit native, FTS, or semantic conditions with no silent substitution |
| Broad context-optimization promise | One pinned question, observable traces, exact receipts, and bounded claims |
| Invisible intervention as product magic | Delivered inside the familiar tool result, explicitly labeled in the current adapter, and fully visible in replay and provenance |
| Hand-built runner assumptions | Harbor isolation plus typed OpenCode SDK capture and immutable artifacts |

## Evidence pipeline

The replay is the harness contract:

```text
pinned checkout
  → isolated native/enriched run
  → immutable raw capture
  → crux.trace.v1 normalization
  → source/citation verification
  → independent answer review
  → anomaly quarantine
  → sanitized portable fixture
  → deterministic browser replay
```

The browser never needs live agents, credentials, indexes, or source checkouts.
Raw captures remain private until sanitized; replay excerpts are content-addressed
and portable.

## Reproducing a run

### Prepare the public repositories

```bash
npm run repos:setup
```

Pinned revisions are declared in [`bench/repos.json`](bench/repos.json).
External repositories are cloned into ignored workspaces rather than vendored.

### Run one typed OpenCode condition

```bash
npm run bench:opencode -- \
  --condition native \
  --directory /path/to/ofbiz-framework \
  --revision 2bc6eefafc91857d2de72c968e1b197790f5451d \
  --prompt bench/prompts/ofbiz-cancel.md \
  --output runs/opencode/example-native.json
```

The runner verifies the checkout revision, starts one isolated OpenCode server,
captures the typed session, and refuses to overwrite an existing output. A
Crux condition additionally requires the project-local plugin overlay and an
explicit FTS or semantic retrieval environment. Follow the exact adapter,
health-check, bridge, and anomaly contracts in [`HARNESS.md`](HARNESS.md); do not
infer semantic setup from the native command above.

Harbor qualification and normalization entry points are available as:

```bash
npm run bench:qualify
npm run bench:normalize -- --help
```

Harbor, model authentication, and semantic-provider setup are optional for the
checked-in demo and required only when producing new raw runs.

## External review

The final evidence pass was performed by Claude Fable 5 from a different model
vendor. The honest label stays attached:

- commissioned by the human;
- post-hoc;
- not blinded;
- the reviewer's mid-day side-channel involvement is disclosed;
- the raw review session remains withheld as an unsanitized capture.

Fable fetched the pinned checkout, verified the decisive answer-pair claims,
corrected one wrong Terra-judge rejection, audited the day's process failures,
and checksummed its ground truth. Its rubric favored the semantic answer, but
the public demo leads with repository receipts rather than a model score.

Read the sanitized digest at
[`reviews/fable-meta-review/digest.md`](reviews/fable-meta-review/digest.md).

## Claim discipline and limitations

What this repository supports:

- a capability–policy gap was observable in these trajectories;
- grep patterns can serve as useful intent signals;
- evidence can be delivered at a familiar tool boundary without requiring the
  agent to select a new specialist tool;
- in the recorded semantic pair, that evidence changed path selection and
  improved coverage while leaving imperfections;
- strong models can be over-enriched, making intervention policy part of the
  product problem.

What it does **not** establish:

- universal accuracy, speed, or token-efficiency improvements;
- that RLHF specifically causes a one-shotability preference;
- that models experience human-like awareness, priming, fluency, or
  precognition;
- a vendor ranking;
- a paper-grade evaluation.

The decisive semantic result is one question, one pinned public repository, and
one run per condition. Judging was initially unblinded; test coverage is mainly
at mocked boundaries; broader task diversity, deterministic reruns, and stronger
contamination controls remain future work.

## Repository map

| Path | Purpose |
| --- | --- |
| [`src/`](src/) | React replay, external-review dossier, receipt surface, and timed build trace |
| [`.opencode/plugins/crux.js`](.opencode/plugins/crux.js) | OpenCode grep/Bash boundary adapter |
| [`crux/`](crux/) | Hook parsing, FTS, semantic bridge, evidence bounding, and trace emission |
| [`bench/`](bench/) | Repository setup, Harbor tasks, OpenCode runner, normalization, and live-act tooling |
| [`demo/fixtures/`](demo/fixtures/) | Sanitized portable replay and judgment artifacts |
| [`reviews/fable-meta-review/`](reviews/fable-meta-review/) | External review digest and checksummed ground truth |
| [`submission/`](submission/) | Deterministic video, renderer, score, and live demo script |
| [`BUILD_LOG.md`](BUILD_LOG.md) | Full human-steer / Codex-management build record |
| [`PROVENANCE.md`](PROVENANCE.md) | Prior-work attribution, condition provenance, and public wording |
| [`HARNESS.md`](HARNESS.md) | Replay, raw capture, adapter, failure, and evidence contracts |
| [`BENCHMARK_PLAN.md`](BENCHMARK_PLAN.md) | Shipped deadline matrix and preserved future breadth |

## Acknowledgments

- The original Crux prototype and Claude Opus trailer established the earlier
  hook experiment and confession-shaped visual language.
- [Apache OFBiz](https://github.com/apache/ofbiz-framework) supplies the pinned
  public archaeological codebase.
- [ChunkHound](https://chunkhound.github.io/) supplies the semantic retrieval
  engine used by the recorded semantic condition.
- [Harbor](https://harborframework.com/) supplies isolated benchmark execution
  and trace capture for the FTS ladder.
- [OpenCode](https://opencode.ai/) supplies the typed live harness and plugin
  seam used by the show pair.
- Claude Fable 5 supplied the openly labeled external evidence review; Terra
  reviewers supplied in-day adversarial checks.

---

<p align="center"><strong>The agent still reaches for grep.</strong><br>Crux makes that a better decision.</p>
