# What `cancel_allocation` does

## Direct Python effects

- **Order:** it sets `order.status` to `"CANCELLED"` only when `portion == order.remaining`; otherwise it sets `"PART_CANCELLED"`. It does **not** change `order.remaining` (`src/orders.py:4-5`).
- **Payment:** it synchronously calls `request_void(order.payment)` (`src/orders.py:6`), which only sets that one payment's state to `"VOID_REQUESTED"` (`src/payments.py:1-2`). This records a void request; it does not establish that the payment has already been voided or released.
- **Event boundary:** it returns `{"event": "allocation.cancelled", "portion": portion}` (`src/orders.py:7`). The function does not itself dispatch that event or execute the service rules, so the effects below require external rule-processing infrastructure that is not present in this repository.

## Effects requested by declarative service rules

For an `allocation.cancelled` event, the XML rule declares two unconditional service invocations (`config/service_rules.xml:1-4`):

- **Inventory reservation:** invoke `release_nearest_slot` for the `nearest_slot` field (`config/service_rules.xml:2-3`). That Python service subtracts its supplied `quantity` from `line.nearest_slot`; the code explicitly says this is a historical reservation bucket, not a physical slot (`src/stock.py:1-3`). Neither the XML nor the returned event s
… [bounded for replay]
