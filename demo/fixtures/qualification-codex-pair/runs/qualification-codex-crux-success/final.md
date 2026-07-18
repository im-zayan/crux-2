# What `cancel_allocation` does

## Direct Python effects

- **Order:** it sets `order.status` to `"CANCELLED"` only when `portion == order.remaining`; otherwise it sets `"PART_CANCELLED"`. It does **not** change `order.remaining` (`src/orders.py:4-5`).
- **Payment:** it synchronously calls `request_void(order.payment)` (`src/orders.py:6`), which only sets that one payment's state to `"VOID_REQUESTED"` (`src/payments.py:1-2`). This records a void request; it does not establish that the payment has already been voided or released.
- **Event boundary:** it returns `{"event": "allocation.cancelled", "portion": portion}` (`src/orders.py:7`). The function does not itself dispatch that event or execute the service rules, so the effects below require external rule-processing infrastructure that is not present in this repository.

## Effects requested by declarative service rules

For an `allocation.cancelled` event, the XML rule declares two unconditional service invocations (`config/service_rules.xml:1-4`):

- **Inventory reservation:** invoke `release_nearest_slot` for the `nearest_slot` field (`config/service_rules.xml:2-3`). That Python service subtracts its supplied `quantity` from `line.nearest_slot`; the code explicitly says this is a historical reservation bucket, not a physical slot (`src/stock.py:1-3`). Neither the XML nor the returned event shows how `line` and `quantity` are bound, so the repository does not prove that `quantity` equals `portion`, or that all stock is released.
- **History:** invoke `append_order_history` (`config/service_rules.xml:4`). No implementation of that service is included, so only the requested invocation—not the entry's contents or persistence—can be established here.

**Notification:** the rule invokes `send_full_cancellation_notice` only when `order.remaining == event.portion` (`config/service_rules.xml:5-7`). Thus the declaration requests a full-cancellation notice for the same equality case used by the Python status decision; it declares no notice for a partial cancellation. The notification service implementation is absent, so actual delivery and message content cannot be verified.

## Misleading documentation

The README says cancellation “marks the order cancelled and immediately releases all stock and payments” (`README.md:3`). That is inaccurate: a partial cancellation becomes `PART_CANCELLED` (`src/orders.py:5`); stock release is an event-driven rule request against the historical `nearest_slot` bucket rather than a direct release of all stock (`config/service_rules.xml:2-3`, `src/stock.py:1-3`); and the direct payment result is only `VOID_REQUESTED`, not a completed release (`src/orders.py:6`, `src/payments.py:1-2`).
