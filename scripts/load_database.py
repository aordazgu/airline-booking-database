"""Load the sample schema into a fresh MySQL database or in-memory SQLite."""
import argparse
import csv
import os
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
TABLES = ("customer airline airport route flight booking passenger adult_passenger "
          "minor_passenger employee_passenger booking_flight payment luggage seat_assignment").split()


def populate(db, sqlite=False):
    cur = db.cursor()
    schema = (ROOT / "sql/schema.sql").read_text(encoding="utf8")
    if sqlite:
        cur.execute("PRAGMA foreign_keys=ON")
        schema = schema.replace(" AUTO_INCREMENT", "")
    for statement in schema.split(";"):
        if statement.strip():
            cur.execute(statement)
    for table in TABLES:
        file = "seat_assignments" if table == "seat_assignment" else table
        with (ROOT / f"data/{file}.csv").open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            cur.execute(f"SELECT * FROM {table} LIMIT 0")
            assert header == [col[0] for col in cur.description], table
            rows = [[None if v.strip() in ("", "NULL") else v.strip() for v in row]
                    for row in reader]
        params = ", ".join(["?" if sqlite else "%s"] * len(header))
        cur.executemany(f"INSERT INTO {table} VALUES ({params})", rows)
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        if cur.fetchone()[0] != len(rows):
            raise ValueError(f"Unexpected row count in {table}")
    db.commit()
    cur.close()


def main():
    import mysql.connector

    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true",
                        help="Permanently replace the airline_booking database")
    args = parser.parse_args()
    db = mysql.connector.connect(host=os.getenv("DB_HOST", "localhost"),
                                 user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"])
    try:
        cur = db.cursor()
        if args.reset:
            cur.execute("DROP DATABASE IF EXISTS airline_booking")
        cur.execute("CREATE DATABASE airline_booking")
        cur.execute("USE airline_booking")
        populate(db)
        print("Loaded 14 tables into airline_booking.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
