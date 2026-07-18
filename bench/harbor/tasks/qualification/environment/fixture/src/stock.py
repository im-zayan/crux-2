def release_nearest_slot(line, quantity):
    # nearest_slot is the historical reservation bucket, not a physical slot.
    line.nearest_slot -= quantity
