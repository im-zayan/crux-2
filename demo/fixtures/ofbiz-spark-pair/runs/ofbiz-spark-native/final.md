When an order is canceled in this repo, the system distinguishes between the direct cancellation service logic and declarative follow-up actions.

## Direct effects (in cancellation code path)
- `cancelOrderItem` is the primary service for line cancellation and accepts `orderId`, optional `orderItemSeqId`, `shipGroupSeqId`, and `cancelQuantity` (plus maps for reason/comment/qty overrides) in service definition. A `cancelOrderItemNoActions` variant is explicitly the same Java implementation but documented as having no ECAs attached. [applications/order/servicedef/services.xml:383-409](/app/applications/order/servicedef/services.xml:383)
- The service updates both `OrderItem.cancelQuantity` and `OrderItemShipGroupAssoc.cancelQuantity`; if a shipment-group quantity becomes fully canceled, it deletes that `OrderItemShipGroupAssoc` row. [OrderServices.java:2266-2291](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2266)
- It creates an `OrderItemChange` row for non-promo items with `changeTypeEnumId = ODR_ITM_CANCEL`, and creates an order note indicating canceled quantity. [OrderServices.java:2297-2334](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2297)
- It always calls `cancelOrderItemInvResQty` (quantity-based reverse) after adjusting quantities; this is direct from `cancelOrderItem` for both fully/partially reduced remaining item quantity paths, with a special branch/comment for remaining-shipment behavior on sales orders. [OrderServices.java:2345-2350,2367-2373](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2345)
- Item status is set by service calls inside cancellation:
  - Remaining quantity = 0 → item status `ITEM_CANCELLED` (or `ITEM_COMPLETED` for the partial-case branch comment path).
  - Remaining quantity > 0 → item status is not set in this method, but cancellation status is still written and reservation reversed via `cancelOrderItemInvResQty`. [OrderServices.java:2369-2373,2356-2361](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2356)
- `setItemStatus` performs state validation via `StatusValidChange`, writes new `OrderItem.statusId`, and appends an `OrderStatus` history row for each item. [OrderServices.java:2395-2492](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2395)
- `setOrderStatus` performs status validation, updates `OrderHeader.statusId`, writes an `OrderStatus` history row, and optionally cascades item status when `setItemStatus=Y`. [OrderServices.java:2507-2578,2584-2608](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2507)

## Indirect effects from declarative rules (ECAs)
- On `changeOrderItemStatus` to `ITEM_CANCELLED`, an ECA calls: `cancelOrderInventoryReservation`, `recalcShippingTotal`, `recalcTaxTotal`, `resetGrandTotal`, and `checkOrderItemStatus`. [secas.xml:60-67](/app/applications/order/servicedef/secas.xml:60)
- On `changeOrderItemStatus` to `ITEM_COMPLETED`, only `checkOrderItemStatus` runs. [secas.xml:69-72](/app/applications/order/servicedef/secas.xml:69)
- `checkOrderItemStatus` computes aggregate item states and sets header status to `ORDER_CANCELLED` when all non-cancel checks pass; it does this by calling `changeOrderStatus`. [OrderServices.java:2010-2102](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2010)
- `changeOrderItemStatus` and `cancelOrderItem` are both event points for those ECAs; therefore canceling the last remaining eligible item through `ITEM_CANCELLED` can propagate to `ORDER_CANCELLED`. [OrderServices.java:2347-2361](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2347), [secas.xml:60-67](/app/applications/order/servicedef/secas.xml:60)
- On `changeOrderStatus` to `ORDER_CANCELLED`, ECA triggers `releaseOrderPayments` and `processRefundReturnForReplacement`. [secas.xml:86-90](/app/applications/order/servicedef/secas.xml:86)
- `cancelOrderItem` ECA (`global-commit-post-run`) triggers `recreateOrderAdjustments`, `resetGrandTotal`, and async `sendOrderChangeNotification`. [secas.xml:152-157](/app/applications/order/servicedef/secas.xml:152)
- `sendOrderChangeNotification` commits create an order notification log via `createOrderNotificationLog` in a further ECA. [secas.xml:180-182](/app/applications/order/servicedef/secas.xml:180)

## Payments impact
- `releaseOrderPayments` service is mapped to `PaymentGatewayServices.releaseOrderPayments` and can be invoked without item-level filtering when an `orderId` is provided. [services_paymentmethod.xml:317-323](/app/applications/accounting/servicedef/services_paymentmethod.xml:317)
- `releaseOrderPayments` iterates matching settled/authorized payment preferences and calls `releaseOrderPaymentPreference` for each. [PaymentGatewayServices.java:739-814](/app/applications/accounting/src/main/java/org/apache/ofbiz/accounting/payment/PaymentGatewayServices.java:739)
- `releaseOrderPaymentPreference` calls gateway release service, then `processReleaseResult`; on success sets `OrderPaymentPreference.statusId` to `PAYMENT_CANCELLED` and sets related payments to `PMNT_CANCELLED`. [PaymentGatewayServices.java:911-913,997-1014,1074-1095](/app/applications/accounting/src/main/java/org/apache/ofbiz/accounting/payment/PaymentGatewayServices.java:911)
- Payments are therefore affected automatically only when `ORDER_CANCELLED` status is reached (via the `changeOrderStatus` ECA), or when code explicitly calls `releaseOrderPayments` (for example in `OrderChangeHelper.cancelOrder`). [secas.xml:86-90](/app/applications/order/servicedef/secas.xml:86), [OrderChangeHelper.java:116-131](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderChangeHelper.java:116)

## Totals and history
- Totals are not directly recomputed in `cancelOrderItem` itself; it only sets cancel quantities and status calls. [OrderServices.java:2114-2123,2230-2380](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2114)
- `resetGrandTotal` recomputes header `grandTotal` and `remainingSubTotal` via `OrderReadHelper.getOrderGrandTotal()` and writes `OrderHeader`. [OrderServices.java:1505-1523,1526-1556](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:1505)
- `recalcOrderShipping` and `recalcOrderTax` are separate services used by the cancel ECAs; both run through permission checks and recalc shipping/tax adjustments used for order totals. [OrderServices.java:1625-1664,1865-1906](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:1625)
- History records are written directly in `setItemStatus` and `setOrderStatus` through `OrderStatus` entity creation. [OrderServices.java:2477-2487,2566-2575](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2477)

## Stock reservations
- The cancellation service calls eventually reach `InventoryReserveServices.xml` helpers:
  - `cancelOrderInventoryReservation` iterates all matching `OrderItemShipGrpInvRes` rows and calls `cancelOrderItemShipGrpInvRes` for each.
  - `cancelOrderItemInvResQty` consumes only the needed reservation quantity (or delegates to full cancel when no `cancelQuantity` is supplied).
  [InventoryReserveServices.xml:645-717](/app/applications/product/minilang/product/inventory/InventoryReserveServices.xml:645)
- `cancelOrderItemShipGrpInvRes` handles serialized vs non-serialized inventory differently: serialized sets item to `INV_AVAILABLE` and removes reservation; non-serialized increments ATP via `createInventoryItemDetail` and partially updates or removes reservation row depending on cancel amount. [InventoryReserveServices.xml:719-757](/app/applications/product/minilang/product/inventory/InventoryReserveServices.xml:719)

## Subsystems not automatically changed
- Order cancellation does not directly create refunds here; only `releaseOrderPayments` is triggered by `ORDER_CANCELLED` status, and `processRefundReturnForReplacement` is merely invoked by ECA, not defined in this path as guaranteed refund logic. [secas.xml:86-90](/app/applications/order/servicedef/secas.xml:86)
- `cancelOrderItem` direct logic does not itself invoke notification APIs; it only relies on its ECA to queue `sendOrderChangeNotification`. [OrderServices.java:2114-2380](/app/applications/order/src/main/java/org/apache/ofbiz/order/order/OrderServices.java:2114), [secas.xml:152-157](/app/applications/order/servicedef/secas.xml:152)
