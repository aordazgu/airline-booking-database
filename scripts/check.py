"""Exercise the schema and analytical queries without a MySQL server."""
import sqlite3
from load_database import ROOT, populate

db = sqlite3.connect(":memory:")
populate(db, sqlite=True)


def run(file):
    sql = (ROOT / "sql" / file).read_text()
    return [db.execute(s).fetchall() for s in sql.split(";") if s.strip()]


_, _, routes, months, top, repeat, airlines = run("analysis.sql")
errors, unmatched, subtype_errors, totals = run("validation.sql")
assert not errors and not subtype_errors and len(unmatched) == 152
assert not db.execute("PRAGMA foreign_key_check").fetchall()
assert sum(round(v * 100) for _, v in totals) == 42796844
assert sum(round(row[2] * 100) for row in routes) == round(dict(totals)["Assigned"] * 100)
naive = db.execute("""SELECT SUM(ROUND(p.amount_paid * 100)) FROM payment p
                      JOIN booking_flight bf ON p.booking_id = bf.booking_id
                      WHERE p.payment_status = 'Paid'""").fetchone()[0]
assert naive == 46263847
print("Unadjusted join", naive / 100, "Reconciled", totals)
print("Top routes", routes[:5], "Repeat %", repeat, "Cancellations", airlines)
