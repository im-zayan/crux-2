export type Lane = 'baseline' | 'crux'

export type ReplayEvent = {
  at: string
  kind: 'prompt' | 'tool' | 'result' | 'intervention' | 'claim' | 'answer'
  title: string
  detail: string
  command?: string
  evidence?: Array<{ path: string; lines: string; quote: string }>
}

export type BuildLogEntry = {
  actor: 'Human steer' | 'Codex management' | 'Evidence gate' | 'Observed result' | 'Harness correction' | 'External review'
  time: string
  title: string
  detail: string
  consequence: string
  source: string
}

export const task =
  'When an order is fully or partially cancelled, what changes happen to order state, stock reservations, totals, payments, history, and notifications? Cite the implementation points. Distinguish direct logic from indirect mechanisms.'

export const lanes: Record<Lane, { label: string; note: string; events: ReplayEvent[] }> = {
  baseline: {
    label: 'Luna Fast · native',
    note: '51 tools · 166.3s',
    events: [
      { at: '00:00', kind: 'prompt', title: 'Shared question received', detail: 'OpenCode SDK. GPT-5.6 Luna Fast. Exact repository SHA. Native tools only.' },
      { at: '00:08', kind: 'tool', title: 'Grep', detail: 'Luna starts broad and searches the order surface.', command: 'cancelOrder|cancel.*order|ORDER_CANCELLED|ITEM_CANCELLED|CANCELLED' },
      { at: '00:15', kind: 'tool', title: 'Parallel greps', detail: 'Three more searches fan out across status, reservation, and service definitions.' },
      { at: '00:27', kind: 'result', title: 'Direct paths found', detail: 'The agent follows Java services, service XML, SECAs, Groovy, and MiniLang through 33 reads.' },
      { at: '02:20', kind: 'claim', title: 'Confident cross-layer chain assembled', detail: 'State, reservations, totals, payments, history, and notifications are woven into a coherent explanation.' },
      { at: '02:46', kind: 'answer', title: 'Native answer completed', detail: '51 tool calls in 166.3 seconds. Curated summary of a real single run, not an average.' },
    ],
  },
  crux: {
    label: 'Luna Fast · Crux semantic',
    note: '41 tools · 161.7s',
    events: [
      { at: '00:00', kind: 'prompt', title: 'Shared question received', detail: 'OpenCode SDK. GPT-5.6 Luna Fast. Exact repository SHA. Same native tools.' },
      { at: '00:10', kind: 'tool', title: 'Grep', detail: 'Luna reaches for the familiar tool; Crux reads the pattern as intent.', command: 'cancelOrder(Item|AllItems)?|CancelOrder|cancel.*Order|ORDER_CANCELLED|ITEM_CANCELLED' },
      {
        at: '00:10',
        kind: 'intervention',
        title: 'The grep gained five semantic leads',
        detail: 'The original grep still ran. At the same boundary, Crux returned revision-pinned ChunkHound leads; Luna never had to choose a new tool.',
        evidence: [
          { path: 'applications/order/src/main/java/org/apache/ofbiz/order/order/OrderChangeHelper.java', lines: 'L118', quote: 'The full-cancellation helper and its direct downstream calls.' },
          { path: 'applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java', lines: 'L2263', quote: 'The partial item-cancellation path and its quantity bookkeeping.' },
          { path: 'applications/product/minilang/product/inventory/InventoryReserveServices.xml', lines: 'L645', quote: 'The declarative reservation-release implementation.' },
        ],
      },
      { at: '00:27', kind: 'result', title: 'Parallelism survives', detail: 'The bridge queues Luna\'s parallel greps. All 14 eligible searches receive evidence; none silently falls back to FTS.' },
      { at: '02:18', kind: 'claim', title: 'Cross-layer chain assembled', detail: 'The agent receives 41 supplied leads across Java, XML, Groovy, and MiniLang, then cites checked-out behavior.' },
      { at: '02:42', kind: 'answer', title: 'Semantic answer completed', detail: '41 tool calls in 161.7 seconds. Curated summary; observed difference only; an independent judge decides answer quality.' },
    ],
  },
}

export const buildLog: BuildLogEntry[] = [
  {
    actor: 'Human steer',
    time: 'Before 13:08 BST',
    title: 'The brief was a three-layer artifact, not a prettier benchmark.',
    detail: 'A prior hook prototype and a difficult investigation in a proprietary ERP system supplied the pattern. Build Week would turn it into a trace-backed live experiment, a replay-safe stage artifact that survives latency and model variance, and a transparent meta-experiment in AI-led execution—all grounded in observable calls, pinned source, and rerunnable receipts.',
    consequence: 'The repository had to ship the intervention, the evidence, and the story of how both were built; a slick side-by-side alone would not count.',
    source: 'BUILD_LOG.md · Framing and scope',
  },
  {
    actor: 'Codex management',
    time: 'Before 13:08 BST',
    title: 'The demo zoomed out until the build itself was evidence.',
    detail: 'The human asked Codex to plan and execute with little hand-holding while preserving the real origin story. Codex split the work into experiment, replay, and meta-build narrative; recorded steering separately from execution; recovered the original Claude Opus trailer; and added provenance rules before the public story could outrun the facts.',
    consequence: 'At reveal time, a few human messages can expand into the repository, benchmark, traces, review lanes, and stage UI they caused.',
    source: 'BUILD_LOG.md · Autonomy and the meta-story',
  },
  {
    actor: 'Codex management',
    time: 'Before 13:08 BST',
    title: 'Then the project performed the capability-policy gap live.',
    detail: 'Codex initially treated specialist-tool discovery as optional polish and reached for a familiar hand-built setup. After the human called out the pattern, it inspected the available scaffold, validated the smallest useful React/Vite stack, rejected an observed 37-file monorepo shell, and adopted durable task memory instead of extending a Markdown checklist forever.',
    consequence: 'The agent building a demo about agents ignoring available capabilities briefly became the funniest exhibit in the demo.',
    source: 'BUILD_LOG.md · The project reenacts its own thesis',
  },
  {
    actor: 'Human steer',
    time: 'Before 13:08 BST',
    title: 'Codex self-control became an operational requirement.',
    detail: 'A quoted reminder that Codex can list, rename, and message its own tasks was treated as both a joke and a systems check. One master task kept the build coherent; bounded child work handled separable lanes; durable outputs were promoted into the repository instead of disappearing in side conversations.',
    consequence: 'The reveal could show coordination as an observable product surface, not pretend one uninterrupted genius monologue built the day.',
    source: 'BUILD_LOG.md · Codex self-control, entered into evidence',
  },
  {
    actor: 'Evidence gate',
    time: 'Before 13:08 BST',
    title: 'The builder was removed from the judge\'s chair.',
    detail: 'The human requested atomic checkpoints and fast adversarial review. Fresh Terra-high agents were assigned separate Standards and Spec lanes after logical changes, with review time focused on false claims, broken replay contracts, provenance leaks, irreproducible runs, and demo failure—not taste-only lint theatre.',
    consequence: 'Authorship, validation, and judgment became visibly separate lanes, and the review gate was allowed to fail the work that created it.',
    source: 'BUILD_LOG.md · The builder does not grade the builder',
  },
  {
    actor: 'Evidence gate',
    time: '13:08–13:20 BST',
    title: 'The first flattering score failed contact with the answers.',
    detail: 'On the tiny cancellation fixture, Crux appeared to win 1.0 to 0.0. Inspection showed the native answer was correct: the verifier missed the implementation symbol because it demanded a brittle phrase. The verifier was corrected, seven real interventions remained in the trace, and the fixture was demoted from uplift evidence to hook qualification.',
    consequence: 'The shipped story lost an easy win and gained a rule: inspect the artifact before celebrating the metric.',
    source: 'BUILD_LOG.md · Qualification refused to flatter us',
  },
  {
    actor: 'Human steer',
    time: '13:20–13:38 BST · window',
    title: 'Local compute was not discovered by magic; the human pointed at it.',
    detail: 'The sprint machine was an M5 Max with 128 GB of memory, Ollama, LM Studio, Gemma 4, Qwen 3.6, and mxbai-embed-large already installed. Codex recorded that provenance and kept local inference in a bounded supporting role rather than silently changing the headline benchmark.',
    consequence: 'Available compute became an explicit routing decision—and another example of capability existing before policy notices it.',
    source: 'BUILD_LOG.md · Local compute was, in fact, sitting right there',
  },
  {
    actor: 'Codex management',
    time: '13:20–13:38 BST · window',
    title: '“Use all the things” acquired an actual architecture.',
    detail: 'Harbor received isolated execution and traces; ChunkHound plus local inference received semantic retrieval; Beads held dependency state; Terra-high handled independent review; Luna became a visible producer; the browser handled rendered QA; and Git supplied recoverable checkpoints. Also entered into the permanent record: “cool kids is a banger.”',
    consequence: 'The small product surface was built by coordinating proven capabilities instead of growing a bespoke platform around every problem.',
    source: 'BUILD_LOG.md · Use all the things',
  },
  {
    actor: 'Human steer',
    time: '13:20–13:38 BST · window',
    title: 'Twitter scrolling became org design.',
    detail: 'The human supplied a master-thread, poker-thread, and ephemeral-side-thread topology while reporting their own role as extracting extremely useful alpha from Twitter while bored. The build adopted one durable master, one visible producer child, bounded specialist investigations, and a recurring deadline heartbeat instead of duplicating monitors.',
    consequence: 'The Codex sidebar itself became a visual artifact: project management as part of the demo, not backstage administrative debris.',
    source: 'BUILD_LOG.md · Twitter alpha becomes task topology',
  },
  {
    actor: 'Codex management',
    time: '13:20–13:38 BST · window',
    title: 'Claude breadth was cut; capability gradient became the sharper question.',
    detail: 'When authentication threatened the critical path, the human cut Claude Code and Vendure breadth. The matrix narrowed to pinned OFBiz across Sol high, Luna low, Spark low, and an exploratory local Qwen path, always native versus an explicitly named enrichment condition.',
    consequence: 'The demo stopped pretending to be a vendor leaderboard and asked whether retrieval changes which model is good enough for unfamiliar-codebase archaeology.',
    source: 'BUILD_LOG.md · Cut Claude; test the capability gradient',
  },
  {
    actor: 'Observed result',
    time: '13:38–13:44 BST',
    title: 'The hard baseline was annoyingly good.',
    detail: 'Sol high answered the pinned OFBiz cancellation question natively in 5m34s with 23 tools, reward 1.0, and a dense cross-layer explanation. Its opening search face-planted into a huge minified frontend asset, then recovered through Java, service XML, SECAs, Groovy, and MiniLang.',
    consequence: 'Accuracy uplift could not honestly be the headline; enrichment now had to justify its cost through route quality, earlier evidence, or help for weaker models.',
    source: 'BUILD_LOG.md · The hard baseline was already good',
  },
  {
    actor: 'Observed result',
    time: '13:45–13:54 BST',
    title: 'FTS over-helped the strongest model.',
    detail: 'Sol high plus in-container FTS also scored 1.0. A fresh judge narrowly preferred its extra verified indirect paths, but it took 30 tools and about 451 agent-seconds versus 23 tools and 293 seconds native. That is valid additional detail purchased at a conspicuous efficiency loss.',
    consequence: 'The negative result stayed: on this run, Crux should have known when to stay quiet.',
    source: 'BUILD_LOG.md · Frontier quality improved narrowly; efficiency lost clearly',
  },
  {
    actor: 'Observed result',
    time: '13:46–13:50 BST · parallel',
    title: 'A local model changed its cross-layer reading—carefully stated.',
    detail: 'The existing Harbor Qwen adapter ran qwen3.6 locally, native and with one disclosed evidence block. Both passed the coarse verifier, but native claimed the XML released no stock while enriched Qwen connected the declarative rule to a portion-sized reservation release. Because the toy fixture omits the service runner, this is changed inference, not proven runtime semantics.',
    consequence: 'The interesting local result became narrower than “frontier performance for free,” and therefore more credible.',
    source: 'BUILD_LOG.md · A local model changes its cross-layer reading',
  },
  {
    actor: 'Harness correction',
    time: '13:55–14:52 BST · window',
    title: 'Side Sol prevented semantic credit laundering.',
    detail: 'A provenance correction established that ChunkHound was not broken, its interrupted two-minute index was not a benchmark result, the active runtime lived in crux/, and every completed Harbor “Crux on” capture so far was FTS-only. The installed semantic engine and fork revision were recorded without awarding them work they had not performed.',
    consequence: 'Native, FTS, and semantic conditions remained distinct even when collapsing them would have made the story easier.',
    source: 'BUILD_LOG.md · Thank you, Side Sol',
  },
  {
    actor: 'Human steer',
    time: '13:55–14:52 BST · window',
    title: 'The grep was promoted from plumbing to interface.',
    detail: 'The human stopped a design drift: an ordinary grep pattern is revealed intent, not merely a convenient hook event. Only native Grep and conservatively parsed grep-family commands became eligible. Crux would preserve the original search, add compact evidence at that same boundary, and silently decline on timeout, error, or empty retrieval.',
    consequence: 'The product thesis became precise: meet the agent where its policy already goes, then bend that trajectory toward evidence it would not have selected.',
    source: 'BUILD_LOG.md · The grep is the interface',
  },
  {
    actor: 'Harness correction',
    time: '14:52–14:56 BST',
    title: 'A canary proved the context crossed the boundary—and exposed the wrong harness.',
    detail: 'A live Codex hook reproduced CRUX_CANARY_7F3A even though its scoped rg returned no match, proving additional context reached the model. Then the human pointed out that authenticated OpenCode already exposed a typed plugin seam and SDK capture. Its native canary returned NO_CONTEXT; Crux returned CONTEXT_PRESENT while preserving the command. A later full capture was rejected because the plugin covered Bash but Luna used built-in grep.',
    consequence: 'The team kept the proof, switched to the more hackable live harness, extended the typed seam, and retained the rejected capture under an honest filename.',
    source: 'BUILD_LOG.md · The sentinel turns green',
  },
  {
    actor: 'Harness correction',
    time: '14:58 BST',
    title: 'Semantic finally meant semantic.',
    detail: 'ChunkHound completed an OFBiz index with Voyage 4 Large and rerank 2.5 at the exact pinned revision. Revision validation was tightened to allow only disposable harness overlays. The semantic sentinel returned five chunkhound-host leads with retrieval_mode semantic, status ok, and no FTS substitution; independent review then caught a raw-command regression, missing replay status, missing health handoff, and queueing risk.',
    consequence: 'The bridge crossed the real host boundary, the health contract bound retrieval to the checkout SHA, and every fallback remained visible rather than algorithmically ambiguous.',
    source: 'BUILD_LOG.md · Semantic means semantic',
  },
  {
    actor: 'Observed result',
    time: '15:10–15:15 BST',
    title: 'The full semantic pair includes the corpses.',
    detail: 'Two FTS-labelled captures with zero insertion were rejected. The first genuine semantic run enriched seven searches and explicitly failed six when Luna\'s parallel greps outran the queue. After adapting the harness to measured latency, the rerun enriched 14/14 eligible greps with 41 leads, no fallback, and no retrieval errors: 41 tools in 161.7s versus native\'s 51 tools in 166.3s. One observed pair is not a causal speed claim.',
    consequence: 'Independent review preferred semantic coverage because it found the live cancellation orchestration native omitted, while preserving the verdict as “better coverage, still imperfect.”',
    source: 'BUILD_LOG.md · The full semantic pair, without laundering the failures',
  },
  {
    actor: 'External review',
    time: '15:44–16:04 BST',
    title: 'Fable checked the checkout, the reviewers, and the whole day.',
    detail: 'A commissioned, non-blinded Claude Fable 5 review fetched the pinned revision, verified decisive disagreements, disclosed its side-channel involvement, checksummed the ground-truth bundle, audited the Terra judge, quantified roughly 51 human messages against roughly 900 tool calls, and gave process integrity its strongest mark. The mechanical kill shot: native confidently documented orderProcessXPDL.xml, a fossil with no live engine registration or references; the semantic path surfaced OrderChangeHelper.cancelOrder, called by the live checkout flow.',
    consequence: 'The stage story no longer asks the audience to trust an 84/100 meta-grade—or any model judge. The reviewer supplies provenance; rerunnable repository receipts supply authority.',
    source: 'BUILD_LOG.md · A different vendor grades the whole day',
  },
]

export const externalReview = {
  reviewer: 'Claude Fable 5 (Anthropic) · 2026-07-18',
  answerScores: { native: 58, semantic: 93, gap: 35 },
  honestLabel: 'Post-hoc external review by a different vendor\'s model, commissioned by the human. Not blinded. The reviewer\'s mid-day side-channel involvement—including recommendations relayed into the build thread—is disclosed. The sanitized digest is public; the raw review session remains an unsanitized capture and is withheld under the repository\'s raw-run rules.',
  method: 'Fable fetched the exact pinned OFBiz revision, checked material answer claims against source, and tied build-process findings to commit SHAs, review paths, run artifacts, and a SHA-256 ground-truth manifest. The public surface leads with commands and files a skeptic can rerun, not model authority.',
  verdict: 'The semantic answer wins this single paired comparison because it found the live full-cancellation orchestration that the native answer missed. Both answers contained real citations; the semantic answer still had two mechanism-wording defects. This is better coverage in one trace-backed pair, not a universal accuracy or speed claim.',
  comparison: 'Reviewer rubric: semantic 93 vs native 58 under an aggressive weighting of direct-vs-indirect attribution (40), completeness (25), claim accuracy (25), and citation hygiene (10). These are reviewer scores, not the public proof; the mechanical receipts below are the proof surface.',
  findings: [
    {
      title: 'Native confidently documented a fossil.',
      detail: 'The native answer presented orderProcessXPDL.xml as the full-cancellation workflow. At the pinned SHA, no workflow engine is registered and repository-wide search finds zero references to that file outside itself.',
      receipt: 'framework/service/config/serviceengine.xml contains no workflow registration; `gh api -X GET "search/code" -f q="repo:apache/ofbiz-framework orderProcessXPDL" --jq .total_count` returns 0.',
    },
    {
      title: 'That fossil inverted the core attribution.',
      detail: 'Native said reservation and payment release happen only indirectly through ECAs. The live OrderChangeHelper.cancelOrder path calls cancelOrderInventoryReservation and releaseOrderPayments directly; ECAs fire in addition.',
      receipt: 'Pinned OrderChangeHelper.java lines 116–136 and 228–249, checksummed in the external review ground-truth bundle.',
    },
    {
      title: 'The semantic answer\'s extra coverage survived checkout verification.',
      detail: 'Product-store status overrides, ship-group cancelQuantity, the order-edit payment path, and the no-ECA promo-cancellation route all resolved to real source. Spot-checked citations in both answers were genuine; the difference was path selection and attribution, not fabricated references.',
      receipt: 'Pinned OrderServices.java lines 4302–4326 plus services.xml cancelOrderItemNoActions and the ground-truth manifest.',
    },
    {
      title: 'The semantic answer remained imperfect.',
      detail: 'Reservation consumption was described as proportional when the implementation is sequential or greedy, and one runSyncIgnore attribution was muddled. Neither defect changes the answer\'s central conclusion, but both remain visible.',
      receipt: 'External review digest · Part 1 semantic-answer dings; verified against the pinned checkout.',
    },
    {
      title: 'The reviewer reviewed the reviewers.',
      detail: 'Terra-high was directionally right to prefer semantic coverage but incorrectly rejected the second reservation cancellation as unsupported. The second cancellation is real: the direct helper call is followed by the ITEM_CANCELLED ECA; only the semantic answer\'s mechanism wording was imprecise.',
      receipt: 'OrderChangeHelper.cancelOrder plus the ITEM_CANCELLED rule in secas.xml at the pinned revision.',
    },
  ],
  scores: [
    { label: 'Leverage / orchestration', score: 88 },
    { label: 'Process integrity', score: 91 },
    { label: 'Honesty & claim discipline', score: 89 },
    { label: 'Artifact quality', score: 80 },
    { label: 'Training-harness potential (as-is)', score: 68 },
  ],
  steering: 'Deduplicated logs show roughly 51 human messages and 10,200 characters across about three hours—one message every 3–4 minutes—against roughly 900 tool calls and 1,230 agent-side events. That steering produced 27 commits, 8+ benchmark runs, and a working replay app. Fable\'s conclusion: high leverage, not autonomy.',
  integrity: [
    'The review gate\'s founding commit failed its own review as “not actually a review gate,” then was hardened.',
    'Review caught a fabricated A/B whose native and enriched captures used different task hashes; the checked-in pair now shares one task id.',
    'A flattering 1.0-vs-0.0 result was rejected when inspection showed the native answer was correct and the phrase verifier was brittle.',
    'A supposed Crux speed win with zero injected evidence and a later queue-timeout run were quarantined under explicit rejected filenames.',
    'The shipped artifact retains the strong-model efficiency loss, the narrowed local-model claim, and the semantic answer\'s remaining defects.',
    'A private local path that leaked into public provenance was caught in review and scrubbed.',
  ],
  steeringTax: 'About a quarter of human steering—roughly 13 messages and 40 minutes—went into reversing one decision to hand-roll a hook-delivery seam instead of adopting the already-working, more hackable harness. It took three consecutive challenges. That is an observed capability-policy gap / one-shotability prior inside the build itself; training-dynamics explanations remain hypotheses. The detour was not worthless: it produced the injected-context canary later inherited by the working lane.',
  trainingAssessment: 'The real skeleton exists: pinned revision, matched native/enriched trajectories across a capability ladder, immutable raw captures, normalized trace schema, mechanical citation checks, independent judging, and quarantine for invalid runs. Fable scored the as-is potential 68/100: credible infrastructure for a preference-pair data factory, but still a sprint artifact at the wrong scale.',
  limitations: 'One task and one hard public repository; n=1 for the decisive semantic pair; judging was initially unblinded and not repository-verified; mocked-boundary test coverage; no task/repository diversity, deterministic rerun study, or contamination control beyond a smell test. The review itself is commissioned, post-hoc, non-blinded, and had disclosed side-channel involvement.',
}
