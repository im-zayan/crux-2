#!/bin/bash

cat > /app/answer.md <<'EOF'
`src/orders.py` directly sets the order to cancelled. `config/service_rules.xml`
releases `nearest_slot` reservations and writes history. Payment moves to
`void_requested`; notifications run only for a full cancellation.
EOF
