"""Check every project/week against the source CSVs, including bad-answer tests."""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


def run_checks():
    _, definitions = app.app.run()
    get_workload = definitions["get_workload"]
    verify = definitions["verify_numbers"]
    ask = definitions["ask"]
    combinations = 0
    for project in ask("SELECT project_id FROM projects").to_dicts():
        monday = date(2026, 12, 28)
        while monday.year <= 2027:
            roster, holidays, capacity = get_workload(project["project_id"], monday)
            verify(project["project_id"], monday, roster, capacity)
            combinations += 1
            monday += timedelta(days=7)
    roster, holidays, capacity = get_workload(1, date(2027, 1, 18))
    assert capacity == 32
    assert roster[0]["employee"] == "Alex Morgan"
    assert roster[0]["committed_hours"] == 60
    assert roster[0]["over_capacity_hours"] == 28
    assert get_workload(1, date(2027, 1, 4))[2] == 40
    # The source observes Juneteenth on Friday June 18, rather than Saturday June 19.
    assert get_workload(1, date(2027, 6, 14))[2] == 32
    original = roster[0]["committed_hours"]
    roster[0]["committed_hours"] = original + 1
    try:
        verify(1, date(2027, 1, 18), roster, capacity)
    except AssertionError:
        print("PASS: the verification refuses an incorrect SQL total.")
    else:
        raise AssertionError("The check accepted an incorrect answer.")
    roster[0]["committed_hours"] = original
    try:
        verify(1, date(2027, 1, 18), roster + [roster[0]], capacity)
    except AssertionError:
        print("PASS: the verification refuses a duplicated employee.")
    else:
        raise AssertionError("The check accepted a duplicate employee.")
    print(f"PASS: {combinations} project/week combinations match Python source-file calculations.")
    print("Known example: Alex Morgan, 60 committed hours, 32 capacity, 28 above capacity (Jan 18 week).")
    print("Ordinary week: 40 capacity. Observed Juneteenth week: 32 capacity.")
    return definitions


if __name__ == "__main__":
    run_checks()
