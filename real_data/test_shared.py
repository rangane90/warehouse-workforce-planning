import csv
import tempfile
import unittest
from pathlib import Path
from build_shared import build, validate_bytes, validate_report


class SharedImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, headers, rows, sep=";"):
        with (self.root / name).open("w", newline="", encoding="utf-8") as file:
            csv.writer(file, delimiter=sep).writerows([headers, *rows])

    def fixture(self):
        self.put("Product.csv", ["Reference"], [["A"], ["B"]])
        self.put("Storage_Location.csv", ["originalLocation", "x", "y", "z"],
                 [["X", 10, 20, 1]], ",")
        self.put("Customer_Order.csv", ["Reference", "quantity (units)", "creationDate", "waveNumber", "operator"], [
            ["A", 3, "03/02/2023 08:00", "1", "order-name"],
            ["A", 1, "03/02/2023 07:00", "1", "order-name"],
            ["B", 2, "03/02/2023 09:00", "2", "order-name"],
        ])
        self.put("Picking_Wave.csv", ["waveNumber", "reference", "quantityToPick (units)", "locations", "operator"], [
            ["1", "A", 1, "X", "pick-name"],
            ["1", "A", 1, "X", "pick-name"],
            ["1", "A", 1, "UNMAPPED", "pick-name"],
        ])

    def test_conservation_and_mapped_subset(self):
        self.fixture()
        doc = build(self.root)
        validate_report(doc)
        s, waves = doc["summary"], doc["waves"]
        self.assertEqual((s["sharedWaves"], s["orderOnlyWaves"]), (1, 1))
        self.assertEqual((s["orderUnits"], s["pickUnits"], s["mappedPickUnits"]), (6, 3, 2))
        self.assertEqual(s["unmatchedDemandAtWaveProduct"], 3)
        w = waves[0]
        self.assertEqual(w["allocations"], {"OP-001": 3})
        self.assertEqual(w["stops"][0]["units"], 2)  # repeated lines preserved
        self.assertEqual(w["firstOrder"], "2023-02-03T07:00")
        self.assertNotIn("pick-name", str(doc))
        self.assertNotIn("order-name", str(doc))

    def test_no_silent_conservation_failure(self):
        self.fixture()
        doc = build(self.root)
        doc["waves"][0]["mapped"] = 1
        with self.assertRaisesRegex(ValueError, "conservation"):
            validate_report(doc)

    def test_wrong_bytes_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            validate_bytes("Product.csv", b"<html>not a dataset</html>")

    def test_bad_product_is_not_silently_discarded(self):
        self.fixture()
        self.put("Product.csv", ["Reference"], [["B"]])
        with self.assertRaisesRegex(ValueError, "join fields"):
            build(self.root)


if __name__ == "__main__":
    unittest.main()
