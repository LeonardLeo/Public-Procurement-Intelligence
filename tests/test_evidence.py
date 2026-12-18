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

    def test_recovered_identity_reconciles_exactly(self):
        original=json.loads((ROOT/"cohort-network.json").read_text())
        recovered=json.loads((ROOT/"identity-diagnostics-recovered.json").read_text())
        self.assertEqual(recovered["baseline_workflow_run"],original["workflow_run"])
        self.assertEqual(recovered["workflow_run"],48381723974)
        self.assertEqual(len(recovered["cohorts"]),3)
        for a,b in zip(original["aggregate"]["cohorts"],recovered["cohorts"]):
            self.assertEqual(a["day"],b["day"])
            self.assertEqual([p["sha256"] for p in a["acquisition"]["pages"]],b["source_page_sha256"])
            rows=b["identity_diagnostics"]
            self.assertEqual(len(rows),6)
            self.assertEqual(len({(r["buyer_status"],r["supplier_status"]) for r in rows}),6)
            self.assertTrue(all(set(r)=={"currency","buyer_status","supplier_status","award_count","value"} and r["currency"]=="GBP" for r in rows))
            g=a["network"]["network_by_currency"]["GBP"]
            total=lambda rs:sum((Decimal(r["value"]) for r in rs),Decimal(0))
            self.assertEqual(sum(r["award_count"] for r in rows),a["network"]["baseline"]["included_awards"])
            self.assertEqual(total(rows),Decimal(g["observed_value"]))
            self.assertEqual(total(r for r in rows if r["supplier_status"]=="resolved_reference"),Decimal(g["supplier_allocated_value"]))
            self.assertEqual(total(r for r in rows if r["buyer_status"]==r["supplier_status"]=="resolved_reference"),Decimal(g["both_identified_value"]))
            expected={"resolved_reference":"single_supplier_identifier_resolved","invalid_or_missing_identifier":"single_supplier_identifier_unresolved","multiple_supplier_entries":"multiple_supplier_entries"}
            for key,reason in expected.items():
                rs=[r for r in rows if r["supplier_status"]==key]
                self.assertEqual(sum(r["award_count"] for r in rs),a["network"]["supplier_resolution_counts"][reason])
                self.assertEqual(total(rs),Decimal(g["allocation_reason_value"][reason]))
    def test_acquisition_workflows_manual_and_guarded(self):
        for name in ("source-probe","record-probe","cohort-study","wider-study"):
            text=(ROOT.parent.parent/".github/workflows"/(name+".yml")).read_text()
            self.assertNotIn("  push:",text)
            self.assertIn("  workflow_dispatch:",text)
            self.assertIn("default: false",text)
            self.assertIn("if: inputs.source_terms_reviewed == true",text)

    def test_frozen_field_presence_denominators(self):
        c=json.loads((ROOT/"cohort-network.json").read_text())["aggregate"]["cohorts"]
        self.assertEqual(len(c),3)
        expected=[("2024-06-03",338,224,229),("2024-06-04",274,186,187),("2024-06-05",361,232,235)]
        for x,(day,n,a,objects) in zip(c,expected):
            self.assertEqual(x["day"],day)
            s=x["schema"]
            self.assertEqual(s["counts"]["releases"],n)
            self.assertEqual(s["release_field_presence"]["tender"],n)
            self.assertEqual(s["release_field_presence"]["awards"],a)
            self.assertEqual(s["counts"]["award_objects"],objects)
            self.assertEqual(sum(p["release_count"] for p in x["acquisition"]["pages"]),n)
