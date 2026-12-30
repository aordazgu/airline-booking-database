# Airline Booking Database & Revenue Analysis

**MySQL · Python · Relational modeling · Revenue reconciliation**

A booking can cover several tickets, but a payment belongs to the booking. How much money can we attribute to each route without counting the same payment twice?

## Key findings

The original ticket join overstated paid receipts by **$34,670.03 (8.1%)**. It repeated 155 payments with multiple matching tickets and dropped 152 payments without a ticket. The corrected analysis preserves all 939 paid records.

![Removing $111,375.15 in repeated payments and restoring $76,705.12 in unmatched payments brings the total to $427,968.44.](images/results.svg)

## Data and methods

The [14 sample CSVs](data/) include 1,000 customers, 300 flights, 1,000 bookings and 1,000 ticket records. The [schema](sql/schema.sql) separates customer, passenger and payment records. Each ticket links one passenger to one flight and booking.

```mermaid
erDiagram
    CUSTOMER ||--o{ BOOKING : makes
    BOOKING ||--o{ PAYMENT : receives
    BOOKING ||--o{ BOOKING_FLIGHT : contains
    PASSENGER ||--o{ BOOKING_FLIGHT : holds
    FLIGHT ||--o{ BOOKING_FLIGHT : serves
    ROUTE ||--o{ FLIGHT : defines
```

[Full ERD](docs/erd.pdf) · [Logical model](docs/logical-model.pdf)

The [analysis](sql/analysis.sql) splits each paid amount evenly across linked tickets. It assigns leftover cents in ticket ID order and keeps unmatched payments in a separate bucket. A second query [checks each payment](sql/validation.sql) against the sum of its allocations. The same checks flag passengers with missing, conflicting or mismatched subtype records.

## Results

Of the $427,968.44 paid, **$351,263.32** could be assigned to routes. The remaining $76,705.12 had no matching ticket. Together they account for every cent.

Among customers with at least one confirmed booking, 39.22% booked more than once.

JFK to Honolulu ranked first by allocated receipts ($28,565.59), followed by Los Angeles to Miami ($17,334.86). The SQL also compares observed months with `LAG`, identifies the top spending decile with `NTILE`, and calculates cancellation rates for bookings linked to airlines.

## Interpretation and limitations

Investigate the 152 unmatched payments before using route rankings for planning. Equal allocation is an estimate. An airline would ideally supply ticket-level payment amounts, fee allocations and refunds. The sample does not establish actual airline profitability. The schema checks passenger type labels, while the validation query checks membership across subtype tables.

## Reproduce the analysis

Run from the repository root with Python 3.11+.

```bash
python3 scripts/check.py
```

This offline check uses the Python standard library and in-memory SQLite. It removes MySQL's auto-increment modifier, loads all CSVs with foreign keys enabled, runs the analysis and checks the totals against the sample.

For MySQL 8.0.16+ use a dedicated development instance and an account with database, table and view creation privileges. Set the variables shown in [.env.example](.env.example) in your shell. The loader reads the environment directly.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DB_HOST=localhost DB_USER=airline_demo
read -rs DB_PASSWORD
export DB_PASSWORD
python scripts/load_database.py
mysql -h "$DB_HOST" -u "$DB_USER" -p airline_booking < sql/analysis.sql
mysql -h "$DB_HOST" -u "$DB_USER" -p airline_booking < sql/validation.sql
```

The [loader](scripts/load_database.py) stops if the database exists. **Only use `--reset` on a disposable instance. It deletes and recreates the entire airline_booking database.**

To redraw the payment waterfall with Matplotlib, install the dependencies in `requirements.txt` and run [`python scripts/plot_results.py`](scripts/plot_results.py). The script reads the original payment and ticket CSVs.

## Project background

Cal Poly SLO · BUS 393 · Christina Balingit, Maya V. Karl, Marshall Moore, Arturo Ordaz-Gutiérrez and Courtney Yuen.

[Original reports](reports/) and [course queries](reports/original-queries.sql) preserve the initial submission, including the old revenue calculation and column names. Use the current [SQL directory](sql/) for analysis.
