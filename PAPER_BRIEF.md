# “I Just Reached for Bash”

## A Build Week demo about learned action priors and invisible context priming in coding agents

**Working title:** *I Just Reached for Bash: The Capability–Policy Gap in Coding Agents*

**Artifact:** an interactive, funny, side-by-side demonstration backed by a small behavioral experiment.

**Status:** paper/demo brief, not yet a claim of established mechanism.

## Abstract

Coding agents are often given specialized tools that would make a task easier: semantic search, dependency maps, schema explorers, report indexes, or purpose-built retrieval systems. Yet the agent frequently ignores them and reaches for familiar primitives such as shell commands, grep, and full-file reads. It may even explain afterward that the specialized tool would have helped, without having selected it during the task.

We call this the **capability–policy gap**: possessing or understanding a capability does not imply that the agent's learned action policy will select it. One possible contributor is a **one-shotability prior**. Familiar primitives offer a short, well-rehearsed trajectory from action to visible result; unfamiliar tools require discovery, parameter learning, and delayed payoff. Post-training data, interface friction, action frequency, and the immediate availability of a plausible shell command may all contribute. The present project treats these as hypotheses rather than attributing the effect conclusively to RLHF.

Crux explores a peculiar intervention. Instead of persuading the agent to choose a better tool, it accepts the habitual action as an intent signal. The agent greps; Crux extracts the pattern, retrieves relevant dependency, structural, or semantic evidence, and adds a compact result while preserving the original search. When retrieval fails, the failure is traced and the grep proceeds without added context. In earlier experiments, agents often incorporated the evidence without remarking that an intervention had occurred. The subjective effect resembles precognition: the context required for the next reasoning step appears just before the agent realizes it needs it.

The Build Week demo makes the hypothesis visible through an explicitly illustrative legacy-system scene, then separates that scene from measured runs on pinned public repositories. The measured comparison is native versus Crux within each harness. Tool-available-but-unselected and mandated-tool conditions remain future controls rather than claims supported by the lean run.

## The observation

The motivating exchange is not “the model cannot use the tool.” It is closer to:

> **User:** You had a semantic code-search tool. Why did you run six greps?
>
> **Agent:** Yeah, I don't know. Grep seemed sufficient, so I kept grepping.

The agent can often:

1. describe what the specialized tool does;
2. agree that it would have been useful;
3. use it successfully when explicitly forced;
4. nevertheless fail to select it during an open-ended trajectory.

This suggests that tool-use failures should not be reduced to capability or instruction-following failures. They may arise during action selection: the policy repeatedly chooses the locally obvious move even when another trajectory has higher expected global value.

## Core hypothesis

### Capability–policy gap

An agent can have enough knowledge to use a tool while assigning it too little probability during ordinary action selection.

### One-shotability prior

When several actions could make progress, the agent disproportionately selects the action that:

- is frequent in its training trajectories;
- has familiar syntax and predictable output;
- produces an immediate, inspectable result;
- does not require first learning a tool's affordances;
- looks capable of solving the current subproblem in one turn.

`bash`, `rg`, and `sed` are especially attractive under this account. They are composable, ubiquitous, and one-shottable. A specialized retrieval tool may be globally better but locally more expensive: the agent must notice it, inspect its schema, choose parameters, interpret unfamiliar output, and only then continue the task.

This is plausibly related to post-training trajectories and reward structure, but the project should not state “RLHF causes this” without a controlled study. Other explanations include tool-description quality, harness affordances, model familiarity, latency, context placement, and the simple availability of a satisfactory default action.

## The Crux intervention

Crux does not initially try to change the selected action. It changes what the agent receives after selecting it.

```text
ordinary loop

intent -> familiar action -> ordinary result -> next action

Crux loop

intent -> familiar action -> boundary intervention
                         -> ordinary result + intent-relevant evidence
                         -> next action
```

The agent's habitual action becomes a carrier for a better information policy.

Examples:

- A literal grep result arrives with the importing and imported modules most likely to determine its meaning.
- A request to read a 1,300-line file returns a structural roadmap or a task-relevant section.
- A query for “order status” arrives with evidence that three different status lifecycles exist.
- A schema lookup is paired with report logic showing that the UI label does not match the database grain.

This is not merely “more context.” A useful Crux intervention adds compact, query-conditioned evidence that reduces uncertainty about the current question without preventing the agent from checking its own search.

## Why it can feel like precognition

The original observation was that agents often did not notice the enrichment. They simply used it and continued.

An information-theoretic description needs care. Correct context is not literally information-free or always low-surprisal. It can carry substantial information because it sharply reduces uncertainty about the answer. What may be low is its **incongruity** relative to the agent's emerging task model: the evidence is exactly the kind of thing that would make sense next.

Three non-exclusive framings are worth investigating:

1. **Associative priming:** task-relevant concepts become available at the moment the agent processes a related tool result.
2. **Processing fluency:** coherent evidence is integrated with less visible hesitation than irrelevant or contradictory evidence.
3. **Predictive assistance:** the harness estimates the next information need from the action trajectory and satisfies it before the agent explicitly requests it.

“Precognition” is the demo metaphor. “Intent-conditioned search enrichment” is the sober description of the deadline-safe intervention demonstrated here. Neither should be presented as a proven account of a model's internal cognition.

## The generalized problem

The best demonstration is not ordinary symbol retrieval. Modern agents are already good at finding definitions and callers. The harder case is a legacy system where business semantics are encoded in the nearest available field, report, comment, or convention rather than in the declared data model.

### Unfamiliar-codebase spelunking

This is a general unfamiliar-codebase problem, not an ERP-specific one. On first contact with a repository, the agent does not yet know its vocabulary, architectural boundaries, important entry points, or which apparently canonical surfaces are merely adapters and projections. That creates a bootstrapping problem: the agent needs a map to ask good questions, but must ask good questions to build the map.

Familiar primitive tools are especially attractive in this phase because they produce immediate evidence without requiring an accurate model of the repository. The first plausible grep result can then anchor the investigation. Subsequent reads and searches elaborate that early hypothesis, even when the real behavior crosses modules, generated artifacts, configuration, persistence, or external conventions.

Crux can intervene before that local trajectory hardens:

- translate a vocabulary-poor query into related domain terms and symbols;
- show dependency and caller context around an apparently decisive match;
- expose competing implementations, projections, and sources of truth;
- identify evidence located in tests, migrations, reports, configuration, or documentation rather than the expected source file;
- preserve contradictions instead of allowing the first coherent explanation to become the answer.

The expected benefit should rise with **semantic distance**: the distance between the words in the user's question and the names, files, and fields that actually encode the answer. Literal symbol lookup has low semantic distance and is a weak showcase for Crux. Reconstructing a business process, hidden invariant, cross-cutting lifecycle, or undocumented convention has high semantic distance and is the intended case.

This suggests stratifying evaluation tasks by semantic distance and architectural spread rather than simply by repository size. A million-line codebase with excellent naming may be easier than a small system whose real rules live across misleading fields and incidental artifacts.

The fictional benchmark system should contain realistic traps:

- a field labelled `salesOrder` that actually stores a sales-order-line identifier;
- a `baseWorkOrder` value that resembles a foreign key but is only a grouping string;
- header completion that disagrees with operation-level progress;
- manufacturing completion, shipment, and invoice closure represented as different lifecycles;
- parent-child records that establish intent but not physical material flow;
- human-entered blocker flags that disagree with stock-allocation arithmetic;
- thousands of generated XML forms and reports, with a small number containing decisive business rules.

The source can be synthetic while preserving pathologies recovered from an investigation into a proprietary ERP system. This makes the demonstration safe, reproducible, and intelligible without exposing the original system.

## Interactive demo concept

### The cast

- **The Confident New Hire:** has excellent general reasoning and every tool, but keeps reaching for Bash.
- **The Annoying Company Historian:** performs the same actions, while Crux quietly adds the evidence that somebody encoded in a report in 2009.

The comparison should not deliberately cripple either model. The comedy comes from recognizable behavior, not a rigged “bad agent.”

### What the audience sees

The interface shows only observable or explicitly derived state, not private chain-of-thought:

- current tool call;
- tools available versus tools actually selected;
- files and evidence retrieved;
- a compact “working claim” stated by the agent or extracted from its answer;
- contradictions discovered;
- Crux's predicted next information need;
- context inserted at the boundary;
- tool calls, time, tokens, and evidential coverage.

An unused specialized tool can remain visibly lit in the corner while the baseline agent constructs an increasingly baroque shell pipeline.

### Demonstration beats

1. Both agents receive: **“Is work order W-1042 complete?”**
2. Both have a purpose-built `trace_order_lifecycle` tool.
3. The baseline agent runs grep, reads the schema, finds `status = COMPLETE`, and begins answering.
4. The interface asks it post hoc why it did not use the lifecycle tool. A representative answer appears: “The direct field looked sufficient.”
5. The enriched agent makes the same initial grep.
6. Crux predicts that the header may conflict with operation and shipment state and adds three compact evidence links alongside the requested grep.
7. The enriched agent follows the evidence and returns: “Manufacturing header complete; one operation remains open; commercially dispatched but not invoiced.”
8. The animation rewinds and reveals what Crux inserted. Until the reveal, the intervention looks like the agent knew where to look next.
9. Final line: **“It'll take the credit. Let it.”**

### The XML final boss

The last scenario asks a business question whose decisive rule exists in eight artifacts among several thousand XML/report definitions. The screen briefly fills with XML filenames. The baseline agent searches by plausible field names. Crux groups the corpus by embedded SQL, table touch-set, UI label, and report lineage, then places the relevant artifacts into the next ordinary result.

The joke is not “AI can search 7,000 files.” It is “the database documentation was hidden inside the printer settings for a report nobody has opened since 2011.”

## Experimental conditions

The visual comparison can be backed by a small controlled study:

| Condition | Specialized tool available | Explicit instruction | Boundary enrichment |
|---|---:|---:|---:|
| Native baseline | No | No | No |
| Available tool | Yes | No | No |
| Prompted tool | Yes | Yes | No |
| Crux | Yes | No | Yes |
| Irrelevant enrichment control | Yes | No | Yes, mismatched |

The irrelevant-enrichment condition matters. It distinguishes a useful intent-conditioned intervention from the claim that any extra context helps.

An optional sixth condition can make the specialized tool mandatory. This establishes whether the model is capable of using it when action selection is removed from the experiment.

## Questions and measurements

### H1 — Availability is not selection

Making a specialized tool available will produce a smaller improvement than forcing or invisibly routing the agent through its information.

Measure:

- specialized-tool selection rate;
- turns before first specialized-tool call;
- proportion of trials where the tool is never called;
- post-task recognition that the tool would have helped.

### H2 — Familiar trajectories exert momentum

After one successful grep or shell command, the probability of another familiar primitive will rise relative to switching tools.

Measure:

- repeated primitive-tool runs;
- transition probabilities between tool classes;
- whether a nudge changes the current trajectory or is merely acknowledged.

### H3 — Relevant boundary enrichment improves conclusions

Intent-conditioned enrichment will improve conclusion accuracy and evidence coverage while reducing broad exploration.

Measure:

- task correctness;
- required-evidence coverage;
- unsupported claims;
- contradiction detection;
- files and lines read;
- tool calls, tokens, latency, and setup cost.

### H4 — The effect is relevance-sensitive

Irrelevant or excessive enrichment will not reproduce the benefit and may degrade performance.

Measure:

- difference between relevant and mismatched enrichment;
- evidence actually used in the final answer;
- distraction, false synthesis, and context cost.

### H5 — Enrichment can remain phenomenologically invisible

The agent will frequently use enriched evidence without explicitly identifying it as externally inserted.

Measure cautiously:

- whether the response attributes discovery to the hook, the original tool, or itself;
- whether the agent can identify inserted material when asked after the task;
- whether awareness changes when inserted context is visually or textually labelled.

This measures reportable awareness in the transcript, not subjective consciousness.

## Evaluation tasks

Generic retrieval recall is a diagnostic, not the main benchmark. Each task should have:

- a canonical conclusion;
- required supporting artifacts;
- at least one plausible but misleading artifact;
- known contradictions that a strong answer must reconcile;
- acceptable expressions of uncertainty;
- prohibited unsupported claims.

Recommended primary score:

```text
defensibility = conclusion correctness
              + required evidence coverage
              + contradiction handling
              - unsupported claims
```

Retrieval recall@k can still answer whether Crux surfaced the gold evidence. End-to-end defensibility answers whether the agent understood it.

## Apples-to-apples comparison

The public demo may show Codex and Claude Code side by side, but that is theatre rather than a controlled model comparison. The defensible comparisons are paired within each harness:

```text
Codex native       versus Codex + Crux
Claude Code native versus Claude Code + Crux
```

The headline claim should concern the effect of the intervention within a harness. Cross-vendor differences can be shown descriptively without declaring one agent superior.

## Build Week scope

The sprint began with a lean eight-run Vendure/OFBiz matrix, then deliberately
cut to a matched OFBiz Codex capability ladder and exploratory local Qwen pair. The broader
matrix, synthetic corpus, and three-condition design are retained as future
product/evaluation directions, not current acceptance criteria.

### Future expanded study

1. A small synthetic legacy ERP corpus with three strong semantic traps.
2. A runner for at least one real coding agent, with a second adapter if time permits.
3. Baseline, available-tool, and Crux conditions.
4. Trace capture into a common event format.
5. A side-by-side web replay with tool use, evidence, intervention reveals, and final conclusions.
6. Pre-recorded canonical traces so the live presentation cannot be ruined by latency or variance.

### Future nice to have

- a live audience question;
- the irrelevant-enrichment control;
- a post-task “why didn't you use the tool?” interview;
- a scrubber that reveals what each agent knew at each moment;
- a toggle between comic presentation and research telemetry;
- a final XML-corpus visualization.

### Not required

- a production-ready plugin marketplace package;
- a universal semantic index;
- SWE-bench-scale evaluation;
- claims about model consciousness;
- proof that RLHF is the causal mechanism.

## Product shape after the demo

The reusable core should be harness-independent:

1. **Trace observer:** consumes prompts, tool calls, and results.
2. **Intent estimator:** predicts the current information need from observable trajectory state.
3. **Evidence providers:** dependency graph, semantic/structural search, SQL/report extraction, or domain-specific resolvers.
4. **Intervention policy:** decides whether evidence is relevant enough to insert, redirect, or withhold.
5. **Evaluator:** records whether inserted evidence affected the final claim.
6. **Replay UI:** makes otherwise invisible interventions inspectable.

Hooks are one delivery mechanism. Codex hooks, Claude Code hooks, an MCP proxy, or a custom agent loop can all host the same intervention policy. The research object is the policy, not the packaging.

## Claim discipline

The demo may confidently claim:

- agents sometimes fail to select available specialized tools;
- familiar primitive actions can dominate an exploration trajectory;
- tool-boundary middleware can expose or alter that trajectory;
- legacy-system semantics often require evidence beyond the declared schema;
- the experiment measures whether relevant enrichment improves defensible answers.

Until supported by controlled results, it should phrase these as hypotheses:

- RLHF or another post-training method causes the preference;
- the model experiences priming or processing fluency in a human-like way;
- the agent is unaware of the intervention in a subjective sense;
- boundary enrichment universally reduces token use or improves accuracy.

## One-sentence pitch

> Coding agents know they have better tools, but keep reaching for Bash; Crux lets them follow that habit while quietly placing the evidence they were going to need in their path.

## Alternate lines

- **The agent has the capability. Its policy has other plans.**
- **A better tool is useless if the trajectory never reaches it.**
- **The schema says one thing. The business is hiding in a report from 2009.**
- **Crux doesn't make the agent explore better. It makes the habitual path lead somewhere better.**
- **Precognition for agents, implemented as middleware.**
