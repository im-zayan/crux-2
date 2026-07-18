from src.payments import request_void


def cancel_allocation(order, portion):
    order.status = "CANCELLED" if portion == order.remaining else "PART_CANCELLED"
    request_void(order.payment)
    return {"event": "allocation.cancelled", "portion": portion}
