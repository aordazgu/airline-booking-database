-- Run after analysis.sql. Every paid payment must reconcile to the cent (zero rows).
SELECT p.payment_id FROM payment p LEFT JOIN paid_allocations a ON a.payment_id = p.payment_id
WHERE p.payment_status = 'Paid' GROUP BY p.payment_id, p.amount_paid
HAVING COALESCE(SUM(a.allocated_cents), -1) <> ROUND(p.amount_paid * 100);

-- Unmatched payments to investigate (152 rows in the sample).
SELECT p.payment_id, p.booking_id, p.amount_paid FROM payment p
WHERE p.payment_status = 'Paid' AND NOT EXISTS (
    SELECT 1 FROM booking_flight bf WHERE bf.booking_id = p.booking_id
) ORDER BY p.payment_id;

-- Exactly one matching subtype per passenger (zero rows).
SELECT p.passenger_id FROM passenger p
LEFT JOIN adult_passenger a ON a.passenger_id = p.passenger_id
LEFT JOIN minor_passenger m ON m.passenger_id = p.passenger_id
LEFT JOIN employee_passenger e ON e.passenger_id = p.passenger_id
WHERE (p.passenger_type = 'adult') <> (a.passenger_id IS NOT NULL)
   OR (p.passenger_type = 'minor') <> (m.passenger_id IS NOT NULL)
   OR (p.passenger_type = 'employee') <> (e.passenger_id IS NOT NULL);

-- Receipts by allocation status.
SELECT CASE WHEN route_id IS NULL THEN 'Unmatched' ELSE 'Assigned' END AS bucket,
       SUM(allocated_cents) / 100.0 AS receipts FROM paid_allocations
GROUP BY CASE WHEN route_id IS NULL THEN 'Unmatched' ELSE 'Assigned' END ORDER BY bucket;
