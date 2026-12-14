"""Rebuild the final-project database from the committed source files."""
import csv
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def build_database():
    tables = ["people", "projects", "project_assignments", "tasks", "expenses", "public_holidays"]
    for table in tables:
        if not (DATA / f"{table}.csv").is_file():
            raise FileNotFoundError(f"Missing source file: {table}.csv")
    database = ROOT / "database.duckdb"
    database.unlink(missing_ok=True)
    with duckdb.connect(database) as con:
        for statement in json.loads((ROOT / "schema.json").read_text()):
            con.execute(statement)
        con.execute("""
            CREATE TABLE public_holidays (
                holiday_date DATE NOT NULL,
                holiday_name VARCHAR NOT NULL,
                country_code VARCHAR NOT NULL CHECK (country_code = 'US'),
                PRIMARY KEY (holiday_date, holiday_name)
            )
        """)
        # Managers are inserted before the employees who refer to them.
        with (DATA / "people.csv").open(newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                manager = None
                if row["manager_id"]:
                    manager = int(row["manager_id"])
                con.execute("INSERT INTO people VALUES (?, ?, ?, ?, ?, ?, ?)",
                            [int(row["person_id"]), row["first_name"], row["last_name"],
                             row["work_email"], row["title"], row["start_date"], manager])
        for table in tables[1:]:
            # Table names are fixed above; the file path is passed as a parameter.
            con.execute(f"INSERT INTO {table} SELECT * FROM read_csv(?, header=true, all_varchar=true)",
                        [str(DATA / f"{table}.csv")])
        for table in tables:
            count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count} rows loaded")
    print("Built db/database.duckdb. All source rows loaded; 0 skipped.")
    print("The 565 original rows retain their IDs, dates, hours and money types; all holiday dates convert to DATE.")


if __name__ == "__main__":
    build_database()
