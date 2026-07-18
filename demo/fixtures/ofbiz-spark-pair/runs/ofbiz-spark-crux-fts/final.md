When an order line is cancelled, direct service logic and declarative/handler logic both apply.

## Direct behavior in `cancelOrderItem`
- Service entry is `cancelOrderItem` in `applications/order/servicedef/services.xml` (`name="cancelOrderItem"` at lines 383-399), and `cancelOrderItemNoActions` is the same method with ECAs disabled.
- In `OrderServices.cancelOrderItem`:
  - It computes cancelable quantities per order item/ship-group and updates `OrderItem.cancelQuantity` and `OrderItemShipGroupAssoc.cancelQuantity` directly (`OrderServices.java:2167-2271`).
  - It creates `OrderItemChange` + note when applying a cancellation (`OrderServices.java:2297-2329`).
  - It treats “full” vs “partial” item cancel explicitly:
    - Full-line: chooses `ITEM_CANCELLED`/`ITEM_COMPLETED` and invokes `changeOrderItemStatus` (`OrderServices.java:2336-2361`).
    - Partial-line: invokes reservation-cancel service context (`cancelOrderItemInvResQty`) instead of item complete status (`OrderServices.java:2345-2349`, `2360-2373`).
- No payment release or grand-total recomputation is coded directly inside this method body.

## Order state
- Item status updates are performed by `setItemStatus` (`changeOrderItemStatus` service) which stores new item status and writes history records (`OrderServices.java:2395-2487`).
- Header status is changed by `setOrderStatus` (`OrderServices.java:2507-2578`), which sets `OrderHeader.statusId` and creates header `OrderStatus` entries.
- Aggregation logic is in `checkItemStatus` (`OrderServices.java:1968-2097`): if all items cancel, header transitions to `ORDER_CANCELLED` via `changeOrderStatus`.
- Therefore, full-order status change is indirect relative to line cancellation and depends on status aggregation callbacks/services.

## Stock reservations
- Direct reservation decrement for partial cancellation: `cancelOrderItem` calls `cancelOrderItemInvResQty` when full cancellation is not reached (`OrderServices.java:2345-2373`).
- `cancelOrderItemInvResQty` calls `cancelOrderItemShipGrpInvRes` over matching reservations (`InventoryReserveServices.xml:674-717`).
- Non-serialized path (`cancelOrderItemShipGrpInvRes`) creates `InventoryItemDetail` ATP delta and adjusts/removes reservation rows (`InventoryReserveServices.xml:730-748`).
- Serialized path removes/updates serialized reservation availability and status (`InventoryReserveServices.xml:719-749` region).
- Separately, an item-status ECA on `changeOrderItemStatus` with `statusId=ITEM_CANCELLED` also triggers `cancelOrderItemInvResQty` (`secas.xml:60-68`).

## Totals
- `cancelOrderItem` itself does not call `resetGrandTotal` in Java logic.
- Totals are rebuilt through service callbacks:
  - `changeOrderItemStatus` commit ECA invokes `resetGrandTotal` and tax/shipping recalculation-related services (`secas.xml:60-68`).
  - `cancelOrderItem` `global-commit-post-run` ECA invokes `recreateOrderAdjustments` then `resetGrandTotal` (`secas.xml:153-156`).
- So totals are changed automatically via indirect declarative actions, not direct line-cancel code.

## Payments
- `releaseOrderPayments` is not called from `cancelOrderItem` directly.
- It is called by `changeOrderStatus` ECA when status is `ORDER_CANCELLED` (`secas.xml:86-90`).
- `releaseOrderPayments` selects settled/authorized payment preferences and releases each one (`PaymentGatewayServices.java:739-813`).
- On success, preference + payment rows are marked cancelled (`PaymentGatewayServices.java:869`, `1075-1094`).
- Therefore partial cancellation does not always release payments; only flows that reach `ORDER_CANCELLED` status trigger it.

## History
- `setItemStatus` writes item-level status-history entries (`OrderStatus` rows) for each targeted item (`OrderServices.java:2395-2487`).
- `setOrderStatus` writes header-level history entries (`OrderServices.java:2507-2578`).
- `cancelOrderItem` additionally creates order-item change records/notes (`OrderServices.java:2297-2329`).
- The payment cancellation path also updates payment preference status, producing payment-related history in accounting data (`OrderServices.java:4307-4319`, `PaymentGatewayServices.java:869`, `1075-1094`).

## Notifications
- Notification service exists as `sendOrderChangeNotification` (`services.xml:54-58`).
- `cancelOrderItem` has a commit-post ECA that queues `sendOrderChangeNotification` asynchronously (`secas.xml:153-156`).
- `sendOrderChangeNotification` on commit then persists to `OrderNotification` via `createOrderNotificationLog` (`services.xml:91`; `secas.xml:178-181`).

## What is not automatically changed
- `cancelOrderItem` alone does not explicitly: set header to `ORDER_CANCELLED`, release payments, or recompute grand total.
- Full-order state, payments, totals, and some history entries are outcomes of `changeOrderStatus` / `changeOrderItemStatus`/ECAs and helper callbacks, not direct per-item cancellation logic.
