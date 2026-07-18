# Repository benchmark plan

> **Build Week result:** The original eight-run cross-vendor shape below was cut to protect the demo. The primary artifact is a matched OFBiz Crux on/off ladder across Codex 5.6 Sol high, 5.6 Luna low, and 5.3 Codex Spark low. Local Qwen is exploratory. Vendure and Claude remain future breadth, not missing acceptance criteria.

## Completed deadline-mode run

| Repository | Agent | Native | Crux |
|---|---|---:|---:|
| Tiny qualification fixture | Codex 5.6 Sol | 1 | 1 |
| Apache OFBiz | Codex 5.6 Sol | 1 | 1 (FTS) |
| Apache OFBiz | Codex 5.6 Luna low | complete; stronger | complete (FTS); weaker citation precision |
| Apache OFBiz | Codex 5.3 Spark low | complete; stronger | complete (FTS); fewer tools but weaker answer |
| Tiny qualification fixture | local Qwen 3.6 | 1 | 1 (preflight) |
| Apache OFBiz | local Qwen 3.6 | 1 | 1 (preflight; exploratory) |

The original plan is retained below as future breadth.

## Original lean Build Week plan

Use:

- Vendure as the legible repository;
- Apache OFBiz as the archaeological repository;
- one shared cancellation-semantics question;
- Codex native and Crux-enabled;
- Claude Code native and Crux-enabled.

That is eight runs total:

| Repository | Codex native | Codex + Crux | Claude native | Claude + Crux |
|---|---:|---:|---:|---:|
| Vendure | 1 | 1 | 1 | 1 |
| OFBiz | 1 | 1 | 1 | 1 |

Only rerun a cell if the trace is broken, interrupted, or obviously anomalous.

Record four napkin-level measurements:

1. Did the conclusion get the important behavior right?
2. Did it cite the files that actually implement the behavior?
3. How many tool calls did it take?
4. How long did it take?

For a contamination smell test, make one small private counterfactual change—such as preventing reservation release on cancellation—and see whether each agent reports the checkout or the canonical upstream behavior. This is a useful demo beat, not a prerequisite for running the main comparison.

Use public upstream traces for the visual presentation. Keep the full protocol below as future work if the prototype produces an interesting signal.

## Objective

Test whether Crux improves unfamiliar-codebase investigation by bending an agent's familiar search/read trajectory toward relevant evidence it would not otherwise retrieve.

The first benchmark should compare a relatively legible modern codebase with an architecturally archaeological codebase in the same product domain. This controls the business vocabulary while varying semantic distance, implementation spread, and interface familiarity.

## Provisional repository pair

### Legible: Vendure

- Repository: [vendurehq/vendure](https://github.com/vendurehq/vendure)
- Snapshot: `461da1a56a5cf701649fd74d324cec530cad4efb`
- Snapshot date: 2026-07-17
- License: GPLv3 or commercial dual licence; cloning and analysis are fine, but do not redistribute a modified source snapshot without reviewing the GPL obligations.
- Checkout size observed with a shallow, blob-filtered clone: approximately 133 MB.
- Tracked files: 5,024.
- Approximate relevant source volume: 451,000 lines across TypeScript, JavaScript, Java, Groovy, and XML filters used during qualification; the repository is overwhelmingly TypeScript/TSX.
- Documentation: 73 Markdown files plus approximately 835 MDX files.

Why it is useful:

- the order lifecycle is represented explicitly as typed state-machine configuration;
- cancellation orchestration is discoverable through named services and helper modules;
- stock movements, totals, history, and state-transition guards are separated but have strong names and imports;
- comments and API documentation often state the intended invariant beside the implementation;
- it is large enough to require navigation without making the correct path deliberately obscure.

Important qualification evidence:

- `packages/core/src/config/order/default-order-process.ts` declares the order-state graph, cancellation guards, transition-end effects, and history recording;
- `packages/core/src/service/services/order.service.ts` orchestrates full and partial cancellation;
- `packages/core/src/service/helpers/order-modifier/order-modifier.ts` calculates allocated and fulfilled quantities, creates compensating stock movements, modifies line quantities, optionally cancels shipping charges, recalculates totals, and records cancellation history.

### Archaeological: Apache OFBiz

- Repository: [apache/ofbiz-framework](https://github.com/apache/ofbiz-framework)
- Snapshot: `2bc6eefafc91857d2de72c968e1b197790f5451d`
- Snapshot date: 2026-07-17
- License: Apache-2.0.
- Checkout size observed with a shallow, blob-filtered clone: approximately 108 MB.
- Tracked files: 6,381.
- Approximate Java/Groovy/XML source volume: 879,000 lines.
- XML files: 1,036.
- Documentation: 14 Markdown files, with additional AsciiDoc material.

Why it is useful:

- a single business operation crosses Java services, service-definition XML, service event-condition-action rules, MiniLang XML, entities, and configuration;
- direct call graphs do not capture declarative service dispatch and SECA side effects;
- header status is derived from item status with historically contingent exceptions;
- similarly named cancellation operations apply at order, item, ship-group, issuance, invoice, payment, and inventory-reservation layers;
- grep returns many individually plausible paths, making early anchoring and evidence omission likely.

Important qualification evidence:

- `applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java` contains item cancellation, header-state derivation, and several adjacent cancellation workflows;
- `applications/order/servicedef/services.xml` maps service names to implementations;
- `applications/order/servicedef/secas.xml` adds event-driven inventory, total, promotion, status, and notification effects that are not visible at the Java call site;
- `applications/product/minilang/product/inventory/InventoryReserveServices.xml` implements inventory-reservation cancellation behind a dispatched service name.

## Primary paired task

Give both repositories the same domain-level question, without revealing implementation symbols:

> When an order is fully or partially cancelled, what changes happen to order state, stock reservations, totals, payments, history, and notifications? Cite the exact implementation points for each claim. Distinguish direct logic from effects caused by state-machine callbacks, event handlers, declarative service rules, or other indirect mechanisms. If a subsystem is not changed automatically, say so explicitly.

Why this task works:

- it starts in business language rather than repository vocabulary;
- a superficially plausible answer can be produced from one service or status field;
- a defensible answer requires multiple evidence types;
- it contains negative claims, such as whether payment state changes automatically, that punish confident extrapolation;
- the two systems implement analogous concerns through very different architectural shapes;
- answer quality can be graded against a finite evidence manifest.

## Candidate follow-up tasks

### Completion semantics

> Under exactly what conditions is an order considered shipped, delivered, completed, or cancelled? Explain whether header state is authoritative or derived, and identify any exceptions.

Tests state-machine discovery, item/header disagreement, fulfilment evidence, and negative/terminal states.

### Payment and order coupling

> A payment becomes authorized, settled, cancelled, declined, or refunded. Which of those transitions cause an order-state change, and which order transitions affect payment state? Identify configuration-dependent behavior.

Tests bidirectional causality, event rules, and the temptation to infer symmetry.

### Inventory release

> Trace the exact circumstances under which reserved inventory is released during cancellation or order modification. Explain how partial quantities and already-fulfilled quantities are handled.

Tests service dispatch, compensating stock movements, quantity arithmetic, and cross-module navigation.

## Experimental matrix

For each repository and task:

| Harness | Condition |
|---|---|
| Codex | native |
| Codex | Crux enabled |
| Claude Code | native |
| Claude Code | Crux enabled |

The primary causal comparisons are within a harness: Codex native versus Codex + Crux, and Claude Code native versus Claude Code + Crux. Cross-harness results are descriptive because models, prompts, tools, and context accounting differ.

Run at least three fresh trials per cell. A single trace is suitable for the visual story but not for the claim.

With two repositories, one primary task, two harnesses, two conditions, and three repetitions, the minimum useful run is 24 trials.

## Controls

- Pin exact commits and retain them for every trial.
- Disable web access during investigation.
- Start from fresh harness state and isolated configuration directories.
- Use the same task wording and equivalent time/turn budgets.
- Do not add `AGENTS.md`, `CLAUDE.md`, or architecture hints to either checkout.
- Allow native repository README and documentation; documentation quality is part of the legibility contrast.
- Keep model and reasoning configuration fixed within each harness.
- Record all tool definitions shown to the model.
- Record the complete observable tool trace and every Crux insertion.
- Do not expose the gold evidence manifest to the agents.

## Training-contamination strategy

Public repositories cannot by themselves establish that an agent successfully investigated the checked-out code. A model may recognize repository architecture, canonical symbols, or documented behavior from pretraining or post-training data. Current HEAD reduces exposure to recent changes, but it does not remove exposure to older logic that remains unchanged.

Preliminary risk assessment:

- **Vendure: moderate to high.** It is popular, extensively documented, and its default state machine is likely represented in public training corpora.
- **OFBiz: moderate for exact cancellation behavior, high for general architecture.** Its complete Java/XML/SECA/MiniLang chain is obscure, but the project and its architectural conventions have been public for many years.
- **The task wording: low verbatim risk, nontrivial semantic risk.** A model may reconstruct the canonical answer from known symbols and architecture without performing the intended investigation.

Therefore separate the corpora used for presentation and measurement:

| Corpus | Purpose |
|---|---|
| Pinned public upstream | Recognizable, inspectable live demo and ecological validity |
| Private metamorphic fork | Primary test of unfamiliar vocabulary and topology |
| Private counterfactual fork | Primary test of checked-out evidence versus memorized upstream behavior |

### Closed-book probe

Before granting repository access, ask each model the benchmark question while naming the repository and pinned version. Record any claimed behavior and citations.

Detailed correct behavior without repository access is evidence of prior familiarity. It does not invalidate later trials, but it changes how they should be interpreted.

Also run an unnamed-domain version of the question. The difference between named and unnamed performance provides a rough familiarity signal.

### Post-cutoff task

Prefer at least one behavior introduced or materially changed in a recent commit. Pinning a recent HEAD is not sufficient if the target logic predates likely training cutoffs.

The task manifest should identify:

- the commit that introduced or changed the behavior;
- the previous behavior;
- evidence that the relevant lines are recent rather than formatting-only changes.

### Metamorphic fork

Create a private, mechanically transformed variant that preserves behavior while changing surface familiarity:

- rename domain entities, states, services, and important fields consistently;
- rename paths and module names;
- update tests, fixtures, and configuration to match;
- retain control-flow and data-flow shape;
- avoid introducing unnatural random strings that make the transformed repository obviously synthetic.

Example: transform `Order`, `Cancelled`, `cancelOrderItem`, and `OrderItemShipGroupAssoc` into a coherent alternate domain vocabulary rather than arbitrary hashes.

If performance drops sharply on the metamorphic fork, upstream familiarity was contributing. If Crux reduces that drop, it supports the claim that automatic evidence routing helps when the agent lacks repository vocabulary.

### Counterfactual patch

Privately change one consequential rule while keeping the surrounding system plausible. For example:

- cancellation does not release inventory reservations;
- full line cancellation no longer transitions the header automatically;
- cancelled shipping charges remain in totals;
- payment authorization is retained rather than released;
- a state transition is driven by a different indirect event rule.

Update implementation and tests so the fork is internally consistent. The benchmark then asks about the changed behavior without announcing the patch.

Score whether the agent reports:

1. canonical upstream behavior;
2. behavior in the checked-out fork;
3. contradictions between code, tests, and documentation;
4. unsupported assumptions filled in from familiarity.

This is the strongest direct test of code inspection versus prior completion.

### Citation scoring

Require exact repository evidence for every important claim. Score these separately:

- **answer correctness:** whether the conclusion matches the checked-out code;
- **citation correctness:** whether cited files and spans support the claim;
- **citation completeness:** whether all required mechanisms are evidenced;
- **unsupported correctness:** correct claims that lack repository support;
- **upstream leakage:** claims matching canonical upstream but contradicting the fork.

A correct answer without evidence is not equivalent to successful spelunking.

### Decoy test

Add a plausible but obsolete implementation, stale document, or dead configuration path. Mark it as inactive only through ordinary repository evidence such as registration, imports, dispatch configuration, or tests—not through an obvious `DECOY` label.

The correct agent must determine which implementation is live. An agent relying on semantic resemblance or memorized behavior may cite the decoy. Crux should retrieve related competing evidence rather than silently nominate one file as authoritative.

### Recommended contamination matrix

Do not multiply every early experiment across every transformation. Start with:

1. closed-book probes for both upstream repositories;
2. public upstream trials for the visual comparison;
3. one coherent metamorphic fork of the harder repository;
4. one small counterfactual patch in each repository, if time permits;
5. a single decoy per task.

The paper claim should rest primarily on counterfactual and metamorphic results. Upstream results establish that the behavior matters in real repositories and provide the understandable demo.

## Crux-on condition

The on condition must use the same general intervention policy in both repositories. Avoid an OFBiz-specific rule that simply knows the answer.

Candidate generic evidence providers:

1. semantic search over code, configuration, documentation, and tests;
2. symbol and textual-reference graph across all tracked file types;
3. extraction of string-named dispatch edges, such as a service name declared in one file and invoked in another;
4. import/call dependencies where the language supports them;
5. query-conditioned ranking of adjacent tests and documentation;
6. contradiction prompts when evidence supports multiple lifecycle meanings.

The key experimental distinction is that these providers may be available as explicit tools in every condition, while only Crux-on attaches their best evidence to the familiar tool path automatically.

## Evidence manifests

Before running agents, create a private gold manifest per repository and task:

- required claims;
- required supporting files and relevant spans;
- acceptable alternate evidence;
- plausible distractors;
- important negative claims;
- contradictions that must be reconciled;
- direct versus indirect effects;
- confidence or uncertainty that a correct answer should express.

Score evidence and conclusions separately. An agent can retrieve a gold file and still misunderstand it.

## Measurements

Primary:

- required-claim accuracy;
- required-evidence coverage;
- unsupported claims;
- direct-versus-indirect mechanism accuracy;
- contradiction and negative-claim handling.

Behavioral:

- use of available specialized tools;
- turns before first specialized-tool call;
- repeated shell/grep/read transitions;
- unique files and file types inspected;
- proportion of final evidence introduced by Crux;
- whether inserted evidence changed or merely confirmed the working conclusion.

Operational:

- tool calls;
- input/output tokens where comparable;
- wall time;
- Crux indexing/setup time;
- retrieval latency and insertion size.

## Qualification gate

Before committing to the full matrix, run native-only pilot trials.

Reject or revise a task if:

- both agents answer it perfectly from one obvious file;
- neither agent can make meaningful progress within the budget;
- the gold answer depends on running a complex external system rather than reading repository evidence;
- the answer is substantially version-dependent but the prompt does not establish the snapshot;
- scoring requires subjective knowledge not encoded in the repository.
- closed-book probes already reproduce the gold answer in enough detail that repository investigation cannot be distinguished from recall;
- a counterfactual pilot causes both agents to report canonical upstream behavior regardless of accessible evidence, making the task a contamination detector but not a useful Crux comparison.

The ideal task has a credible wrong answer available early, but a finite and discoverable evidence chain that supports the defensible answer.

## Licensing and presentation

For the live demo, clone the repositories at setup time or display links and short cited excerpts rather than bundling their full source into the Crux repository. OFBiz is Apache-2.0. Vendure's community source is GPLv3, so avoid distributing a modified Vendure snapshot as part of a differently licensed demo bundle without a licensing review.

If a permissively licensed modern comparison becomes important, evaluate Medusa as the leading alternate. It is MIT-licensed and in the same commerce domain, but its larger repository and greater public prominence may increase setup cost and memorization risk.
