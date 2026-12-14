"""Refresh the real holiday source files, without changing staffing data."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

SOURCE = "https://date.nager.at/api/v3/PublicHolidays/2027/US"
DATA = Path(__file__).resolve().parent / "data"


def fetch_holidays():
    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()
    records = response.json()
    rows = []
    for holiday in records:
        if holiday["global"] and "Public" in holiday["types"]:
            rows.append({"holiday_date": holiday["date"], "holiday_name": holiday["name"],
                         "country_code": holiday["countryCode"]})
    if not rows:
        raise ValueError("The holiday source returned no nationwide public holidays.")
    # Write only after a successful download, so a failure keeps the saved snapshot.
    DATA.mkdir(exist_ok=True)
    with (DATA / "public_holidays.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["holiday_date", "holiday_name", "country_code"])
        writer.writeheader()
        writer.writerows(rows)
    metadata = {"source": SOURCE, "downloaded_at": datetime.now(timezone.utc).isoformat(),
                "received": len(records), "kept": len(rows),
                "excluded": len(records) - len(rows), "filter": "global=true and types includes Public"}
    (DATA / "holiday_source.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"Holiday download: {len(records)} received, {len(rows)} kept, {len(records)-len(rows)} regional/non-public rows excluded.")
    print("Saved dates as ISO text; db/build.py converts every retained date to DATE.")
    return metadata


if __name__ == "__main__":
    fetch_holidays()
