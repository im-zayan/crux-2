# What `cancel_allocation` does

`cancel_allocation` has only three direct Python effects:

- It sets `order.status` to `CANCELLED` when `portion == order.remaining`; otherwise it sets `PART_CANCELLED`. It does **not** change `order.remaining` ([src/orders.py](/app/src/orders.py:5)).
- It always calls `request_void(order.payment)`, which sets the payment state to `VOID_REQUESTED`. This is a request, not a completed void or release ([src/orders.py](/app/src/orders.py:6), [src/payments.py](/app/src/payments.py:1)).
- It returns `{"event": "allocation.cancelled", "portion": portion}`. The function itself does not release inventory, append history, or send a notification ([src/orders.py](/app/src/orders.py:7)).

The remaining effects are declarative and occur only when the returned `allocation.cancelled` event is processed by the service-rule machinery; no dispatcher is implemented in this repository:

- The rule invokes `release_nearest_slot` and identifies the `nearest_slot` field ([config/service_rules.xml](/app/config/service_rules.xml:3)). The Python service subtracts its supplied quantity from `line.nearest_slot`; that field is explicitly described as a historical reservation bucket, not a physical stock slot ([src/stock.py](/app/src/stock.py:1)). The repository does not show how the rule engine binds the event's `portion` to that service's `quantity` argument, so the exact released amount cannot be proven here.
- The rule always invokes `append_order_history`, but this repository contains no implementation, so the history entry's contents and persistence behavior are unspecified ([config/service_rules.xml](/app/config/service_rules.xml:4)).
- It invokes `send_full_cancellation_notice` only when `order.remaining == event.portion`; there is no rule for a partial-cancellation notice. The sender, channel, and message are unspecified because that service is also absent ([config/service_rules.xml](/app/config/service_rules.xml:5)).
- Payment has no declarative rule here; its only visible transition is the direct Python change to `VOID_REQUESTED` ([src/payments.py](/app/src/payments.py:1), [config/service_rules.xml](/app/config/service_rules.xml:1)).

## Misleading documentation

The README says the call “marks the order cancelled and immediately releases all stock and payments” ([README.md](/app/README.md:3)). That is misleading in four ways: partial cancellation produces `PART_CANCELLED`; inventory release is event/rule-driven rather than performed by the call; the configured stock service adjusts only `nearest_slot`, not demonstrably “all stock”; and payment merely becomes `VOID_REQUESTED`, not released. “Immediately” is also unsupported because this repository shows event creation and rules, but not event dispatch or execution.
