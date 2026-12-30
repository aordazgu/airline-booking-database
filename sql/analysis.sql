-- Split each settled payment across tickets. Assign residual pennies by ticket ID.
-- Keep unmatched payments as a single row with a null route.
DROP VIEW IF EXISTS paid_allocations;
CREATE VIEW paid_allocations AS
WITH tickets AS (
    SELECT p.payment_id, p.booking_id, p.payment_date, f.route_id,
           CAST(ROUND(p.amount_paid * 100) AS SIGNED) AS cents,
           COUNT(*) OVER (PARTITION BY p.payment_id) AS n,
           ROW_NUMBER() OVER (PARTITION BY p.payment_id ORDER BY bf.booking_flight_id) AS seq
    FROM payment p
    LEFT JOIN booking_flight bf ON bf.booking_id = p.booking_id
    LEFT JOIN flight f ON f.flight_id = bf.flight_id
    WHERE p.payment_status = 'Paid'
)
SELECT payment_id, booking_id, payment_date, route_id,
       FLOOR(cents / n) + CASE WHEN seq <= cents % n THEN 1 ELSE 0 END AS allocated_cents
FROM tickets;

-- 1. Rank airport pairs by their estimated share of receipts.
WITH totals AS (
    SELECT a.airport_code AS origin, b.airport_code AS destination,
           SUM(pa.allocated_cents) AS cents
    FROM paid_allocations pa
    JOIN route r ON pa.route_id = r.route_id
    JOIN airport a ON r.origin_airport_id = a.airport_id
    JOIN airport b ON r.destination_airport_id = b.airport_id
    GROUP BY a.airport_code, b.airport_code
)
SELECT origin, destination, cents / 100.0 AS receipts,
       RANK() OVER (ORDER BY cents DESC) AS revenue_rank
FROM totals ORDER BY revenue_rank, origin, destination;

-- 2. Compare consecutive observed months by route, including the unmatched bucket.
WITH monthly AS (
    SELECT route_id, SUBSTR(CAST(payment_date AS CHAR), 1, 7) AS month_key,
           SUM(allocated_cents) / 100.0 AS receipts
    FROM paid_allocations GROUP BY route_id, SUBSTR(CAST(payment_date AS CHAR), 1, 7)
)
SELECT route_id, month_key, receipts,
       receipts - LAG(receipts) OVER (PARTITION BY route_id ORDER BY month_key) AS change_usd
FROM monthly ORDER BY route_id, month_key;

-- 3. Top decile of paying customers, with deterministic tie-breaking.
WITH spend AS (
    SELECT b.customer_id, SUM(p.amount_paid) AS paid
    FROM booking b JOIN payment p ON b.booking_id = p.booking_id
    WHERE p.payment_status = 'Paid' GROUP BY b.customer_id
), ranked AS (
    SELECT customer_id, paid, NTILE(10) OVER (ORDER BY paid DESC, customer_id) AS decile FROM spend
)
SELECT * FROM ranked WHERE decile = 1 ORDER BY paid DESC, customer_id;

-- 4. Repeat booking rate among customers with confirmed bookings.
WITH customers AS (
    SELECT customer_id, COUNT(*) AS bookings FROM booking
    WHERE booking_status = 'Confirmed' GROUP BY customer_id
)
SELECT ROUND(100.0 * AVG(CASE WHEN bookings > 1 THEN 1.0 ELSE 0.0 END), 2) AS repeat_pct
FROM customers;

-- 5. Count each linked booking once per airline. Unlinked bookings have no airline.
WITH linked AS (
    SELECT DISTINCT f.airline_id, b.booking_id, b.booking_status
    FROM booking b JOIN booking_flight bf ON b.booking_id = bf.booking_id
    JOIN flight f ON f.flight_id = bf.flight_id
)
SELECT airline_id, COUNT(*) AS linked_bookings,
       ROUND(100.0 * AVG(CASE WHEN booking_status = 'Cancelled' THEN 1.0 ELSE 0.0 END), 2)
       AS cancellation_pct
FROM linked GROUP BY airline_id ORDER BY cancellation_pct DESC, airline_id;
