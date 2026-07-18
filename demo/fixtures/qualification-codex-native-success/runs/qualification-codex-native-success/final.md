# What `cancel_allocation` does

`cancel_allocation` has only three direct Python effects:

- It sets `order.status` to `CANCELLED` when `portion == order.remaining`; otherwise it sets `PART_CANCELLED`. It does **not** change `order.remaining` ([src/orders.py](/app/src/orders.py:5)).
- It always calls `request_void(order.payment)`, which sets the payment state to `VOID_REQUESTED`. This is a request, not a completed void or release ([src/orders.py](/app/src/orders.py:6), [src/payments.py](/app/src/payments.py:1)).
- It returns `{"event": "allocation.cancelled", "portion": portion}`. The function itself does not release inventory, append history, or send a notification ([src/orders.py](/app/src/orders.py:7)).

The remaining effects are declarative and occur only when the returned `allocation.cancelled` event is processed by the service-rule machinery; no dispatcher is implemented in this repository:

- The rule invokes `release_nearest_slot` and identifies the `nearest_slot` field ([config/service_rules.xml](/app/config/service_rules.xml:3)). The Python service subtracts its supplied quantity from `line.nearest_slot`; that field is explicitly described as a historical reservation bucket, not a physical stock slot ([src/stock.py](/app/src/stock.py:1)). The repository does not show how the rule engine binds the event's `portion` to that service's `qu
… [bounded for replay]
