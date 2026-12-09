import json,unittest
from pathlib import Path
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[1]/"docs/evidence"
class EvidenceTests(unittest.TestCase):
    def test_cohort_reconciliation(self):
        a=json.loads((ROOT/"initial-source-probe.json").read_text())["aggregate"]
        c=json.loads((ROOT/"cohort-network.json").read_text())["aggregate"]["cohorts"]
        self.assertEqual(c[0]["network"]["baseline"],a["analysis"])
        self.assertEqual(sum(x["schema"]["counts"]["releases"] for x in c),973)
        self.assertEqual(sum(x["metadata"]["ogl_v3_packages"] for x in c),11)
        for x in c:
            g=x["network"]["network_by_currency"]["GBP"];b=x["network"]["baseline"]
            self.assertEqual(sum(x["network"]["supplier_resolution_counts"].values()),b["included_awards"])
            self.assertEqual(sum(map(Decimal,g["allocation_reason_value"].values())),Decimal(g["observed_value"]))
            self.assertLessEqual(Decimal(g["both_identified_value"]),Decimal(g["supplier_allocated_value"]))
    def test_history_reconciliation(self):
        a=json.loads((ROOT/"record-history.json").read_text())["aggregate"]
        self.assertEqual(sum(v.get("successful_records",0) for v in a["groups"].values()),19)
        self.assertEqual(sum(v.get("future_releases",0) for v in a["groups"].values()),6)
