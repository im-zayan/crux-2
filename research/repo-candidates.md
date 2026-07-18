# Candidate repositories for the Crux codebase-spelunking demo

Research snapshot: 2026-07-18. Repository sizes, file counts, and line counts below are measurements from shallow clones of the named commit; star counts are only rough indicators of likely benchmark contamination and will drift.

> **Superseded candidate study.** This was the first repository screen. The Build Week implementation subsequently selected Vendure and Apache OFBiz so both lanes could answer the same commerce cancellation question. `BENCHMARK_PLAN.md` and `AGENTS.md` are canonical; GoAlert and BlueSeer remain documented alternatives only.

## Original recommendation (superseded)

Use **Target GoAlert** as the well-structured repository and **BlueSeer ERP** as the archaeological repository.

This is a better comparison than “a good small library versus a bad ERP.” Both applications contain consequential, stateful business behavior, and both can support the same task archetype:

> Given an object in a particular state and an event or configuration change, determine what happens next, when, and why. Cite the complete execution path and any exceptions.

The contrast is in how that truth is encoded:

| | GoAlert | BlueSeer ERP |
|---|---|---|
| Domain | On-call alerting and escalation | Manufacturing ERP and EDI |
| Principal languages | Go, TypeScript, GraphQL, PostgreSQL | Java, Swing form XML, inline SQL, SQLite/MySQL |
| Snapshot | [`630775a`](https://github.com/target/goalert/tree/630775ab3aefc0925a31bdc672141130e7652719) | [`7c193c4`](https://github.com/blueseerERP/blueseer/tree/7c193c46a8dee0c1c535728a9ceba281c9449f47) |
| Approximate checkout | 1,897 files; 14 MB shallow clone; ~146k Go lines including generated/support code | 2,122 files; 229 MB shallow clone; ~442k Java lines; bundled databases and assets |
| License | [Apache-2.0](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/LICENSE.md) | [MIT](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/LICENSE) |
| Popularity signal | ~2.8k stars | ~166 stars |
| Local execution | `make start`; Docker, Go, Node, PostgreSQL | Maven/Ant plus Java; the repository includes a refresh script and SQLite test data |
| Expected contamination | Medium | Low |

“Archaeological” is not a judgment on the usefulness of the software or its maintainers. Here it specifically means that an unfamiliar reader must reconstruct behavior across large files, duplicated paths, UI-generated artifacts, SQL, configuration, and data.

## 1. GoAlert — preferred “good” repository

Repository: [target/goalert](https://github.com/target/goalert)

### Why it fits

GoAlert is a mature on-call application whose advertised job is scheduling, notification, and automated escalation. It has a single-command development path and a self-contained demo image; its development guide documents the toolchain, PostgreSQL setup, smoke tests, unit tests, and Playwright tests ([README](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/README.md), [development setup](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/docs/development-setup.md)).

The architecture is legible without being trivial. The engine has named managers and an explicit cycle, while the decisive escalation behavior lives in substantial PostgreSQL CTEs behind those interfaces. For example, the escalation manager derives current on-call users from users, rotations, and schedules; handles new policies, deleted steps, repeats, forced escalations, maintenance windows, and “no one on call”; and then emits structured alert-log metadata ([engine composition](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/engine/engine.go), [escalation SQL](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/engine/escalationmanager/db.go), [transaction and log path](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/engine/escalationmanager/update.go)). The repo also records architectural decisions such as moving SQL out of Go strings through `sqlc`, which gives the agent useful—but not complete—orientation ([ADR 000002](https://github.com/target/goalert/blob/630775ab3aefc0925a31bdc672141130e7652719/docs/adrs/000002-implement-sqlc-for-database-queries.md)).

This is a good test of Crux's claim because plain text search can find `escalation`, but a correct answer still requires joining orchestration, SQL state transitions, notification creation, logs, and tests.

### Candidate benchmark tasks

1. **Live policy mutation**

   > An unacknowledged alert is currently on an escalation-policy step. While it is active, that step is deleted and the policy is shortened. What decides the next step, when does it happen, can the policy repeat, who is notified, and what audit metadata is written?

   Required evidence should include the engine cycle, the `deletedSteps` query, the transaction/logging path, and a relevant smoke test. Seductive incomplete answer: “the alert restarts at step zero.”

2. **No one on call versus maintenance**

   > Compare a newly triggered alert whose first step resolves to no users with the same alert while its service is in maintenance. Are messages or notification cycles created, is the alert escalated, and what will the log say?

   Required evidence spans schedule/rotation resolution, service maintenance filtering, channel actions, the `NoOneOnCall` calculation, and alert logs. Seductive incomplete answer: “both suppress notifications.”

3. **Callback result path**

   > Trace what happens when a voice/SMS notification callback requests acknowledge versus escalate. Which persisted state changes, which manager observes it, and when can another notification be sent?

   The callback switch is visible in the engine, but the defensible answer must follow the alert store, outgoing-message state, cycle timing, and idempotency behavior.

### Tradeoffs

- It is not tiny: generated GraphQL/TypeScript and hundreds of migrations can add noise.
- Full smoke tests need PostgreSQL; the documented development environment uses Docker.
- At roughly 2.8k stars it may occur in model training. Use obscure behavioral compositions, not README questions, and pin the exact commit.
- Its explicit naming may make native agents fairly strong. That is desirable: the “on” condition should have to beat a capable baseline.

## 2. BlueSeer ERP — preferred archaeological repository

Repository: [blueseerERP/blueseer](https://github.com/blueseerERP/blueseer)

### Why it fits

BlueSeer is unusually close to the original Crux motivation while remaining public and MIT-licensed. It covers general ledger, inventory, purchasing, order management, shipment, MRP, job tracking, and several EDI formats. It is a Java Swing desktop application in which each business function is a `JPanel`; class names and menu permissions are stored in the database and panels are loaded using reflection ([README: functionality and runtime architecture](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/README.md)).

The code has extreme retrieval pathologies. At the pinned snapshot, `OVData.java` is about 25k lines, `DTData.java` about 15k, and several domain data classes are 5–12k lines. Shipment confirmation logic updates line shipped quantities and statuses, then derives the order header as closed or backordered ([shipment data path](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/src/com/blueseer/shp/shpData.java#L2807)). Closely related logic also appears deep inside the 25k-line general utility/data file, including reversal behavior ([utility path](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/src/com/blueseer/utl/OVData.java#L17876)). Other consumers do not consistently use one vocabulary: open-order queries variously consider `open`, `commit`, or `backorder`, while at least one MRP query joins header and line status for equality ([open shipment orders](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/src/com/blueseer/shp/shpData.java#L1680), [MRP demand query](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/src/com/blueseer/utl/OVData.java#L23205)).

This means the first plausible definition is unlikely to be the whole business rule. Crux can help by enriching the agent's habitual `rg`/Bash path with parallel definitions, callers, reports, forms, database fields, and contradictions.

Setup is more manageable than the checkout initially suggests: the repository documents Maven and Ant builds, supplies a Linux refresh script, and includes SQLite data for a test instance ([build instructions](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/README.md), [test refresh script](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/test/refresh_test_linux.sh)). Static interrogation does not require launching Swing.

### Candidate benchmark tasks

1. **What does “complete” mean for a sales order?**

   > A two-line sales order is shipped partially, then the remainder is shipped, then one shipment is reversed. Give the header status, each line status, shipped quantity, and remaining demand after each event. Identify any consumer that could disagree with a simplistic status-only answer.

   Required evidence should include both shipment update/reversal implementations, header derivation, remaining-demand queries, and the program-tag values. Seductive incomplete answer: “the header is closed when total shipped quantity equals total ordered quantity.” The code actually reasons through line states, and consumers differ.

2. **Which orders are eligible to ship or plan?**

   > Enumerate the status combinations under which a sales order can appear in shipment selection, order browsing, and MRP demand. Are `partial`, `commit`, and `backorder` synonyms? If not, explain the operational difference evidenced by code.

   This is ideal for contradiction discovery: several locally reasonable queries encode different sets.

3. **EDI order ingestion to inventory demand**

   > Trace a generic XML or X12 order from mapping configuration through persistence to the field used by planning as unfulfilled demand. Which mapping/configuration artifacts determine the interpretation, and which values are defaults rather than input?

   Evidence must cross sample EDI structures/data, the EDI mapper, sales-order persistence, and the MRP/demand query. The repository explicitly supports X12, EDIFACT, CSV, flat-file, XML, and JSON mappings ([EDI scope](https://github.com/blueseerERP/blueseer/blob/7c193c46a8dee0c1c535728a9ceba281c9449f47/README.md)).

### Tradeoffs

- The repository's current build guide requests a very recent JDK; launching the UI is slower and less deterministic than static analysis.
- Automated tests are much thinner and less conventional than GoAlert's, so the benchmark authors must build the oracle carefully from code plus a small SQLite fixture.
- Generated NetBeans `.form` files, vendored jars/assets, translations, and bundled databases inflate naive indexing. This is a feature for the visual demo but a confound for pure retrieval metrics.
- It has low likely training contamination (~166 stars), which makes it particularly valuable.

## Ranked alternatives

### Well-structured alternatives

#### 3. Healthchecks — easiest reliable fallback

[healthchecks/healthchecks](https://github.com/healthchecks/healthchecks), BSD-3-Clause, Python/Django, ~10.2k stars. Snapshot inspected: [`8e81783`](https://github.com/healthchecks/healthchecks/tree/8e8178308433e77f4543c76ebbb15606e74553f1), about 1,302 files and 45k Python lines.

Why: it defaults to SQLite, documents a direct `manage.py test` workflow, and has unusually crisp state-transition tests ([README and setup](https://github.com/healthchecks/healthchecks/blob/8e8178308433e77f4543c76ebbb15606e74553f1/README.md)). A strong task asks exactly when a period-based, cron-based, or OnCalendar check moves through `up`, `grace`, `started`, and `down`, and when that display status becomes a persisted `Flip` that sends alerts. The oracle is anchored in [`Check.get_status`](https://github.com/healthchecks/healthchecks/blob/8e8178308433e77f4543c76ebbb15606e74553f1/hc/api/models.py#L299), deterministic timezone/schedule tests ([model tests](https://github.com/healthchecks/healthchecks/blob/8e8178308433e77f4543c76ebbb15606e74553f1/hc/api/tests/test_check_model.py)), and the atomic transition in [`sendalerts`](https://github.com/healthchecks/healthchecks/blob/8e8178308433e77f4543c76ebbb15606e74553f1/hc/api/management/commands/sendalerts.py).

Tradeoff: its compact, conventional architecture and comprehensive tests may make the task too easy; popularity raises contamination risk. Also, the maintainer explicitly prohibits AI-generated contributions, so use it only as a read-only benchmark and do not submit generated issues or patches ([contribution policy](https://github.com/healthchecks/healthchecks/blob/8e8178308433e77f4543c76ebbb15606e74553f1/CONTRIBUTING.md)).

#### 4. Traccar — stronger semantic-distance fallback

[traccar/traccar](https://github.com/traccar/traccar), Apache-2.0, Java, ~7.5k stars. It is a GPS tracking server supporting a large number of device protocols. Candidate tasks: trace how a raw protocol position becomes a geofence enter/exit notification; or determine precedence among server, group, device, and computed attributes. Those require navigating protocol decoders, event handlers, permissions, model attributes, and notification templates. The project documents Maven builds and a runnable server in its [repository README](https://github.com/traccar/traccar). Tradeoff: protocol breadth creates noise, but much of it is repetitive rather than business-semantic; integration fixtures need careful selection.

### Archaeological alternatives

#### 5. OpenBoxes — closest domain backup

[openboxes/openboxes](https://github.com/openboxes/openboxes), EPL-1.0, Groovy/Grails plus JavaScript, ~857 stars. It is a healthcare inventory and supply-chain system born from emergency medical logistics and designed for flexible warehouse processes ([project README](https://github.com/openboxes/openboxes)). Candidate tasks: determine when stock is “available” versus “on hand” versus allocated across lots/bins; or trace a shipment through pending, shipped, received, and discrepancy states. It has excellent domain relevance and low-to-medium contamination. Tradeoff: Grails/Node/MySQL setup is heavier, and the EPL is less permissive than Apache/MIT.

#### 6. Dolibarr — maximum public legacy, maximum confounding

[Dolibarr/dolibarr](https://github.com/Dolibarr/dolibarr), GPL-3.0+, PHP/JavaScript, ~7.4k stars. It has around 100 optional modules, long-lived upgrade compatibility, hooks/triggers, multiple databases, document generators, and country-specific accounting rules ([README](https://github.com/Dolibarr/dolibarr)). Candidate tasks: determine when an order is considered fully shipped and billable across partial standalone shipments; or trace which price/tax value wins with multicurrency, customer-specific prices, and country tax rules. It would make a spectacular final boss. Tradeoff: the repository and domain surface are so large that setup/index time and model context limits may dominate the intervention being measured; GPL is acceptable for analysis but not as permissive as the preferred pair.

## Benchmark design notes

### Do not make repository quality the only manipulated variable

Run all four conditions on both repositories:

| Repository | Native | Crux-enriched |
|---|---:|---:|
| GoAlert | Codex and Claude Code | Codex and Claude Code |
| BlueSeer | Codex and Claude Code | Codex and Claude Code |

The credible claims are within-agent deltas (`Codex native` vs `Codex + Crux`, and likewise for Claude Code). Cross-agent results are useful theater but are not controlled enough to establish which agent is better.

### Pin tasks, not only commits

Each task should contain:

- a canonical conclusion;
- required evidence locations or propositions;
- at least one seductive but incomplete artifact;
- contradiction(s) the answer must reconcile;
- an allowed uncertainty statement;
- a deterministic test or fixture where practical.

Score conclusion accuracy, required-evidence coverage, unsupported claims, contradiction discovery, time, tokens, and tool calls. Retrieval recall@k is only diagnostic: the outcome of interest is whether the agent assembled a defensible model of the behavior.

### Reduce contamination without making a synthetic toy

1. Freeze exact SHAs and record the full prompts before running any model.
2. Prefer compositional questions whose answer is not a symbol name or documentation heading.
3. Search repository docs and issues for the exact question and expected answer before accepting a task.
4. Include at least one task based on an obscure or recent behavior, then validate it with tests.
5. Run a canary prompt asking the model to answer without tools. If it already gives the complete repository-specific answer, reject that task.
6. Optionally apply the same small, private, behavior-preserving perturbation to both conditions—for example renaming a domain field and updating its consumers. This detects memorized answers, though it should be reported separately from the untouched-repository benchmark.

## Suggested first pilot

Before building the full visual arena, run eight sessions on one task:

- GoAlert “live policy mutation,” Codex/Claude, on/off;
- BlueSeer “sales-order completion and reversal,” Codex/Claude, on/off.

Cap each run at the same wall-clock time and context budget. Capture every tool call, context insertion, claim revision, and cited artifact. These two tasks should reveal the central effect quickly: whether enriching a tool path the agent already chooses produces broader evidence and fewer premature conclusions, even when the agent never explicitly elects to use a novel retrieval tool.
