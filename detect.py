"""Build a store-day completeness report from full inventory snapshots."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_snapshot(path, day, expected):
    quantities = {}
    store = None
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["business_date", "store_id", "sku", "units"]:
            raise ValueError(f"{path.name}: invalid header")
        for line, row in enumerate(reader, 2):
            if None in row or not all(row.values()):
                raise ValueError(f"{path.name}:{line}: incomplete row")
            if row["business_date"] != day or row["store_id"] not in expected:
                raise ValueError(f"{path.name}:{line}: unexpected date or store")
            if store is not None and row["store_id"] != store:
                raise ValueError(f"{path.name}: more than one store in a snapshot")
            store = row["store_id"]
            sku, units = row["sku"], int(row["units"])
            if sku in quantities or units < 0:
                raise ValueError(f"{path.name}:{line}: duplicate SKU or negative units")
            quantities[sku] = units
    if store is None:
        raise ValueError(f"{path.name}: empty snapshot")
    return store, quantities


def report(root, day):
    day = date.fromisoformat(day).isoformat()
    with (root / "expected_stores.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["store_id"]:
            raise ValueError("Invalid store roster header")
        stores = [row["store_id"] for row in reader]
    if not stores or not all(stores) or len(stores) != len(set(stores)):
        raise ValueError("Store roster must contain unique, nonempty store IDs")
    expected = set(stores)
    deliveries = defaultdict(list)
    inbox = root / "inbox"
    if not inbox.is_dir():
        raise FileNotFoundError(f"Missing inbox directory: {inbox}")
    for path in sorted((inbox / day).glob("*.csv")):
        store, snapshot = read_snapshot(path, day, expected)
        deliveries[store].append((path.name, snapshot))

    rows = []
    for store in sorted(stores):
        files = deliveries[store]
        units = None
        if not files:
            status = "missing"
        elif any(snapshot != files[0][1] for _, snapshot in files):
            status = "conflicting"
        else:
            status = "received" if len(files) == 1 else "replayed"
            units = sum(files[0][1].values())
        rows.append({"business_date": day, "store_id": store, "status": status,
                     "units": units, "files": [name for name, _ in files]})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default="2025-02-03")
    parser.add_argument("--data", type=Path, default=HERE / "data")
    args = parser.parse_args()
    print(json.dumps(report(args.data, args.date), indent=2))
