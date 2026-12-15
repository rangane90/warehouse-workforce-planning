import copy
import json
from pathlib import Path
import re
import unittest
from analyze import balanced, model, render

def fixture():
    return {
        "summary": dict(orderRows=3,pickRows=3,orderUnits=12,pickUnits=9,sharedWaves=2,orderOnlyWaves=1,mappedPickRows=3,firstOrder="2023-01-05",lastOrder="2023-01-07"),
        "waves": [
            dict(id="001",ordered=8,planned=7,mapped=7,firstOrder="2023-01-05T07:42",allocations={"OP-001":6,"OP-002":1}),
            dict(id="002",ordered=2,planned=2,mapped=0,firstOrder="2023-01-06",allocations={"OP-001":2}),
            dict(id="003",ordered=2,planned=0,mapped=0,firstOrder="2023-01-07",allocations={}),
        ],
    }

class WorkforceTests(unittest.TestCase):
    def test_integer_balancing_conservation_and_same_people(self):
        before = {"OP-001":8,"OP-002":2,"OP-003":1}
        out = balanced(before)
        self.assertEqual(out,{"OP-001":4,"OP-002":4,"OP-003":3})
        self.assertEqual(sum(out.values()),sum(before.values()))
        self.assertEqual(set(out),set(before))
        self.assertLessEqual(max(out.values())-min(out.values()),1)
        self.assertEqual(balanced({}), {})

    def test_stable_remainder_and_one_person_noop(self):
        self.assertEqual(balanced({"OP-002":2,"OP-001":2,"OP-003":1}),{"OP-001":2,"OP-002":2,"OP-003":1})
        self.assertEqual(balanced({"OP-001":6}),{"OP-001":6})

    def test_matching_default_order_only_and_mapped(self):
        out = model(fixture())
        self.assertEqual(out["defaultWave"],"001")
        self.assertEqual(out["waves"][0],["001",8,7,7,"2023-01-05",[[1,6],[2,1]]])
        self.assertEqual(out["waves"][2],["003",2,0,0,"2023-01-07",[]])
        self.assertEqual(out["stats"]["medianPeakBefore"],6)
        self.assertEqual(out["stats"]["medianPeakAfter"],4)
        self.assertEqual(out["stats"]["multiOperatorWaves"],1)

    def test_bad_values_and_raw_names_are_rejected(self):
        src = fixture()
        for field,value in (("ordered",-1),("mapped",8),("planned",True),("allocations",{"A person":7})):
            with self.subTest(field=field):
                data = copy.deepcopy(src)
                data["waves"][0][field] = value
                with self.assertRaises(ValueError):
                    model(data)

    def test_source_unit_reconciliation(self):
        f=fixture()
        f["summary"]["pickUnits"]+=1
        with self.assertRaisesRegex(ValueError,"totals"):
            model(f)

    def test_duplicate_waves_and_safe_inline_json(self):
        f=fixture()
        f["waves"][1]["id"]="001"
        with self.assertRaisesRegex(ValueError,"duplicate"):
            model(f)
        self.assertNotIn("</script>",render("<!-- WAVE_DATA -->",{"payload":"</script>"}))

    def test_committed_demo_matches_snapshot_metadata(self):
        here = Path(__file__).parent
        artifact = (here / "index.html").read_text(encoding="utf-8")
        payload = re.search(r'<script type="application/json" id="case-data">(.*?)</script>', artifact).group(1)
        demo = json.loads(payload)
        manifest = json.loads((here / "verification.json").read_text(encoding="utf-8"))
        self.assertEqual(demo["snapshotSha256"], manifest["sharedSnapshotSha256"])
        self.assertEqual(demo["examples"], manifest["demoWaves"])
        self.assertEqual(set(demo["examples"]), {r[0] for r in demo["waves"]})
        self.assertTrue(demo["examplesOnly"])
        self.assertIn("https://rangane90.github.io/rangane90/lean/warehouse-case/", artifact)
        self.assertEqual({k: manifest["summary"][k] for k in demo["summary"]}, demo["summary"])
        for _, _, planned, mapped, _, allocations in demo["waves"]:
            self.assertEqual(sum(r[1] for r in allocations), planned)
            self.assertLessEqual(mapped, planned)

if __name__ == "__main__":
    unittest.main()
