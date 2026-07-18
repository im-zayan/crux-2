export type Lane = 'baseline' | 'crux'

export type ReplayEvent = {
  at: string
  kind: 'prompt' | 'tool' | 'result' | 'intervention' | 'claim' | 'answer'
  title: string
  detail: string
  command?: string
  evidence?: Array<{ path: string; lines: string; quote: string }>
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
      { at: '02:18', kind: 'claim', title: 'Cross-layer chain assembled', detail: 'The agent follows 41 supplied leads through Java, XML, Groovy, and MiniLang, then cites checked-out behavior.' },
      { at: '02:42', kind: 'answer', title: 'Semantic answer completed', detail: '41 tool calls in 161.7 seconds. Curated summary; observed difference only; an independent judge decides answer quality.' },
    ],
  },
}

export const buildLog = [
  ['Human steer', 'A prior hook prototype showed agents repeatedly choosing Bash and grep. Make it funny, visual, and cross-harness.'],
  ['Codex management', 'Reduced the question to a small paired experiment, pinned public repositories, and made the replay contract the source of truth.'],
  ['Codex execution', 'Recovered the prior work as a private reference, fixed two false-positive captures, proved semantic delivery, and reran after adapting the bridge queue to Luna\'s parallel greps.'],
  ['Visible consequence', 'The end reveal is also a collaboration trace: human direction shaped the project while Codex maintained the harness, evidence gates, and deadline cuts between steering messages.'],
]
