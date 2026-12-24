import shutil
import tempfile
import unittest
from pathlib import Path
from detect import HERE, report

DAY = "2025-02-03"


class FeedTests(unittest.TestCase):
    def test_zero_missing_and_reordered_replay(self):
        rows = report(HERE / "data", DAY)
        self.assertEqual([(r["store_id"], r["status"], r["units"]) for r in rows],
                         [("S01", "received", 0), ("S02", "missing", None), ("S03", "replayed", 11)])
        self.assertEqual(rows[2]["files"], ["002.csv", "003.csv"])

    def test_day_with_no_deliveries(self):
        rows = report(HERE / "data", "2025-02-04")
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r["status"] == "missing" for r in rows))

    def test_late_delivery_updates_only_the_missing_store(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data"
            shutil.copytree(HERE / "data", root)
            before = {row["store_id"]: row for row in report(root, DAY)}
            self.assertEqual(before["S02"]["status"], "missing")

            late = root / "inbox" / DAY / "late.csv"
            late.write_text("business_date,store_id,sku,units\n"
                            f"{DAY},S02,SKU-A,7\n", encoding="utf-8")
            after = {row["store_id"]: row for row in report(root, DAY)}

            self.assertEqual(after.pop("S02"), {
                "business_date": DAY, "store_id": "S02", "status": "received",
                "units": 7, "files": ["late.csv"],
            })
            before.pop("S02")
            self.assertEqual(after, before)

    def test_conflicting_snapshot_with_same_total(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data"
            shutil.copytree(HERE / "data", root)
            conflict = root / "inbox" / DAY / "004.csv"
            conflict.write_text("business_date,store_id,sku,units\n"
                                "2025-02-03,S03,SKU-A,5\n2025-02-03,S03,SKU-B,6\n")
            row = report(root, DAY)[2]
            self.assertEqual((row["status"], row["units"]), ("conflicting", None))
            self.assertEqual(len(row["files"]), 3)
