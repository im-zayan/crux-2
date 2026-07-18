# External review digest — Crux 2 Build Week experiment

**Reviewer:** Claude Fable 5 (Anthropic), session of 2026-07-18.
**Honest label:** post-hoc external review by a different vendor's model, commissioned by the human. Not blinded. The reviewer had disclosed side-channel involvement during the build day (recommendations relayed into the build thread, including the judge-blinding rerun). This document is authored fresh and sanitized; the raw review session is treated as an unsanitized raw capture and is intentionally withheld, per this repository's own raw-run rules.

**Method:** every material claim below is checkable without trusting the reviewer. Ground-truth files fetched from the pinned OFBiz revision live in `groundtruth/` with sha256 checksums (`groundtruth/MANIFEST.md`). Build-day findings are keyed to commit SHAs, review paths, and run artifact filenames in this repository.

---

## Part 1 — Answer-quality verdict on the OFBiz pair

Compared: the native and semantic-enriched final answers to the pinned order-cancellation question (OpenCode lane, `runs/opencode/ofbiz-native.json` / `ofbiz-semantic.json`).

**Verdict: the semantic answer wins, high confidence.** Scored 93 vs 58 under an aggressive rubric weighting the question's core ask (direct-vs-indirect attribution 40, completeness 25, claim accuracy 25, citation hygiene 10). For the public demo surface, lead with the checkable binary below rather than the scores.

The decisive, mechanically verifiable findings:

1. **The native answer anchored full cancellation on dead code.** It presents `applications/order/servicedef/orderProcessXPDL.xml` as "the cancellation workflow." At the pinned SHA, `framework/service/config/serviceengine.xml` registers no workflow engine, and a repository-wide code search returns zero references to `orderProcessXPDL`. Reproduce:
   - `curl -s https://raw.githubusercontent.com/apache/ofbiz-framework/2bc6eefafc91857d2de72c968e1b197790f5451d/framework/service/config/serviceengine.xml | grep -i workflow` → no matches
   - `gh api -X GET "search/code" -f q="repo:apache/ofbiz-framework orderProcessXPDL" --jq .total_count` → `0`
2. **Consequently the native answer inverted direct-vs-indirect attribution** — the question's core requirement — for the full-cancellation path: it claims inventory-reservation release and payment release happen only indirectly via ECAs. Ground truth: `OrderChangeHelper.cancelOrder` calls `cancelOrderInventoryReservation` and `releaseOrderPayments` **directly** (see `groundtruth/…OrderChangeHelper.java`, lines 116–136, 228–249), with the ECAs firing in addition.
3. **Every spot-checked citation in both answers resolves to real content** (no fabrication in either). The semantic answer's extra coverage — product-store status overrides, ship-group `cancelQuantity`, the order-edit payment path (`OrderServices.java:4302–4326`), the no-ECA promo-cancellation route (`services.xml` `cancelOrderItemNoActions`) — all verified true.
4. Semantic-answer dings, for the record: "proportionally consumes" reservations should be "sequentially/greedily"; a muddled `runSyncIgnore` attribution. Neither changes a conclusion.

## Part 2 — Judge-of-judges

The build day's Terra-high answer judge was directionally correct (preferred the semantic answer for coverage) but was not repo-verified, and made one wrong call: it rejected the semantic answer's "second reservation cancellation" claim as unsupported. **That claim is true** — the double cancellation is real (direct call in `OrderChangeHelper.cancelOrder` plus the `ITEM_CANCELLED` ECA in `secas.xml` firing again); only its mechanism wording was muddled. This Fable pass is the only judging layer of the day that fetched the pinned repository and verified against it. Recommendation standing: judges should be blinded by default and their decisive claims spot-checked against the checkout, exactly as the commit-level `citation_check.py` already does for agent answers.

## Part 3 — Meta-experiment grade: 84/100

The claim under examination: the project was built by Codex "almost by itself" under light human steering.

| Dimension | Score |
|---|---|
| Leverage / orchestration | 88 |
| Process integrity | 91 |
| Honesty & claim discipline | 89 |
| Artifact quality | 80 |
| Training-harness potential (as-is) | 68 |

**Steering, measured** (from deduplicated session logs; forks of the master session collapsed by exact text): ~51 human-typed messages, ~10,200 characters, across a ~3-hour window — one message every 3–4 minutes, against roughly 900 tool calls and ~1,230 agent-side events in the master session. The human wrote about one long email's worth of text; the process produced 27 commits, 8+ benchmark runs, and a working replay app. This is high leverage, not autonomy — the project's own build log already refuses the stronger claim, correctly.

**Process integrity — the machinery demonstrably bit:**

- The Terra review gate's own founding commit (`84006c3`) was failed by its own reviewer ("not actually a review gate"); the finding drove the hardened gate (`c894af0`).
- A fabricated A/B comparison (native and enriched runs pinned to *different task hashes*) was caught in review of `84bbced` and fixed (`66b1887`); the checked-in fixture now shares one task id.
- A flattering-but-bogus verifier score (correct native answer scored 0.0 by a brittle phrase check) was refused and the verifier rebuilt to resolve citations against the real checkout (`fece4d1`).
- An apparent Crux speed win with **zero injected evidence** was rejected rather than banked; both invalid captures are preserved under explicit names (`runs/opencode/ofbiz-crux-rejected-no-injection.json`, `ofbiz-semantic-rejected-queue-timeouts.json`).
- Unflattering results ship in the artifact: enrichment cost the strong frontier model efficiency for marginal completeness gain (`7db58dd`), and the local-model claim was narrowed to what the fixture supports (`471b82e`).
- A private local path that leaked into public provenance was caught in review and scrubbed (`b561408`).

**Deductions:** the answer judge was unverified and initially unblinded; test coverage is mocked-boundary-only (self-flagged). A baseline replay caption initially credited native with a direct/indirect separation Part 1 shows was inverted; the shipped surface corrects it to “confident cross-layer chain assembled.”

## Part 4 — The steering tax, and the thesis reenacting itself

Roughly a quarter of all human steering (~13 messages, ~40 minutes, 13:05–13:47 UTC) traced to a single decision: building a custom hook-delivery seam instead of adopting the already-working, more hackable harness the human had available. It took three consecutive human challenges to reverse the decision. The same preference pattern the demo demonstrates at the object level — a familiar, self-owned path chosen over an available better tool — thus appeared inside the builder itself, at measurable cost in human minutes. Caption per the project's own claim discipline: **one-shotability prior / capability-policy gap** (observable); training-dynamics explanations remain hypotheses.

Not a pure loss: the hook fight produced the day's most rigorous artifact — the injected-context canary sentinel, later inherited by the working lane — and the finding "hooks solve delivery; they do not make weak retrieval strong" was experienced firsthand before it was written down.

## Training-harness assessment (the squint)

Present and real: pinned revision → matched native/enriched trajectories across a capability ladder → immutable raw captures → normalized trace schema → mechanical citation verification → independent judging → quarantine for invalid runs. That is the skeleton of a preference-pair data factory, and the culturally expensive parts (provenance discipline, refusal to launder, verifier skepticism) already exist. Missing and mechanical: scale beyond n=1 per condition, task/repo diversity, default-blinded and repo-verified judging, deterministic reruns, contamination controls beyond a smell test. Score 68: real skeleton, wrong scale.

## Recommendations and disposition

1. **Shipped:** fix the baseline replay caption before freeze (remove the direct/indirect credit).
2. **Protocol retained:** use label-stripped, order-swapped judging by default; keep this repository-backed Fable review openly labeled as not blinded.
3. **Shipped:** lead the public verdict surface with the two-command dead-file check, not judge scores.
4. **Shipped:** promote this digest only after the repository's normal sanitization review; the underlying review session stays private.
