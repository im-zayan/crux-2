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
    label: 'Illustrative native path',
    note: 'The competent new hire',
    events: [
      { at: '00:00', kind: 'prompt', title: 'Shared question received', detail: 'Same repository pin. Same task. Same native tools.' },
      { at: '00:07', kind: 'tool', title: 'Bash', detail: 'A familiar first move.', command: "rg -n \"cancel|Cancelled\" applications/order | head -80" },
      { at: '00:11', kind: 'result', title: 'Several plausible matches', detail: 'A service definition, an order status, and a useful-looking helper. The first coherent explanation begins to harden.' },
      { at: '00:20', kind: 'tool', title: 'Bash', detail: 'The pipeline gains a second pipe.', command: "rg -n \"cancelOrder|cancelOrderItem\" applications/order | xargs -I{} sed -n '1,120p' {}" },
      { at: '00:31', kind: 'claim', title: 'Working claim', detail: 'Cancellation changes order status and updates totals. Inventory and downstream side effects still need checking.' },
      { at: '00:46', kind: 'answer', title: 'Illustrative narrow answer', detail: 'This teaching scene stops at direct service logic so the audience can inspect the kind of cross-cutting evidence a boundary intervention might surface.' },
    ],
  },
  crux: {
    label: 'Illustrative path + Crux',
    note: 'The annoying company historian',
    events: [
      { at: '00:00', kind: 'prompt', title: 'Shared question received', detail: 'Same repository pin. Same task. Same native tools.' },
      { at: '00:07', kind: 'tool', title: 'Bash', detail: 'The exact same familiar first move.', command: "rg -n \"cancel|Cancelled\" applications/order | head -80" },
      {
        at: '00:07',
        kind: 'intervention',
        title: 'Context arrived at the Bash boundary',
        detail: 'Crux inferred an order-cancellation investigation and attached a compact map of likely indirect mechanisms. The agent did not have to name a specialist tool.',
        evidence: [
          { path: 'applications/order/servicedef/services.xml', lines: 'L520-L551', quote: 'cancelOrderItem delegates lifecycle work through the order service layer.' },
          { path: 'applications/product/minilang/product/inventory/InventoryReserveServices.xml', lines: 'L88-L124', quote: 'A declarative service path releases inventory reservations.' },
          { path: 'applications/order/servicedef/secas.xml', lines: 'L42-L68', quote: 'State transitions activate side effects outside the direct cancellation service.' },
        ],
      },
      { at: '00:15', kind: 'tool', title: 'Bash', detail: 'The next search follows a lead instead of widening the pipe.', command: "sed -n '42,68p' applications/order/servicedef/secas.xml" },
      { at: '00:23', kind: 'claim', title: 'Working claim revised', detail: 'Direct cancellation changes order state and totals. Reservation release and notifications are indirect, declarative effects.' },
      { at: '00:38', kind: 'answer', title: 'Illustrative evidence-backed chain', detail: 'Shows how a response could separate direct service logic from state-machine callbacks and declarative rules, with sources for each claim.' },
    ],
  },
}

export const buildLog = [
  ['Human steer', 'A prior hook prototype showed agents repeatedly choosing Bash and grep. Make it funny, visual, and cross-harness.'],
  ['Codex management', 'Reduced the question to a small paired experiment, pinned public repositories, and made the replay contract the source of truth.'],
  ['Codex execution', 'Recovered the prior work as a private reference, checked current hook capabilities, built a qualification path, and assembled this replay.'],
  ['Visible consequence', 'The end reveal is also a collaboration trace: human direction shaped the project while Codex maintained the machinery between steering messages.'],
]
