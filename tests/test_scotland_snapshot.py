import copy,json,unittest
from decimal import Decimal
from pathlib import Path
from scripts.profile_scotland import profile

class ScottishSnapshotTests(unittest.TestCase):
    def fixture(self):
        r={"ocid":"fictional-private","id":"one","date":"2026-12-01T00:00:00Z","tag":["tender"],"buyer":{"id":"local-buyer"},"parties":[{"id":"local-buyer","identifier":{"legalName":"Fictional"},"contactPoint":{"email":"PRIVATE_SENTINEL"}}],"tender":{"id":"local-tender","status":"active","value":{"amount":12.34,"currency":"GBP"},"procurementMethod":"open","mainProcurementCategory":"works","tenderPeriod":{"endDate":"2026-11-30T00:00:00Z"},"lots":[{},{}]}}
        b=copy.deepcopy(r);b.update(ocid="fictional-two",id="two");b["tender"].pop("value")
        return {"version":"1.1","publishedDate":"2026-12-14T00:00:00Z","extensions":["example"],"releases":[r,b]}
    def test_profile_and_privacy(self):
        result=profile(json.dumps(self.fixture()).encode())
        self.assertEqual(result["reported_gbp_sum"],"12.34")
        self.assertEqual(result["reported_gbp_values"],1)
        self.assertEqual(result["repeated_local_buyer_tender_key_groups"],1)
        self.assertEqual(result["quality"]["deadline_before_release"],2)
        self.assertEqual(result["quality"]["buyer_exact_identifier_resolved"],0)
        self.assertEqual(result["quality"]["immature_90_day_horizon"],2)
        self.assertFalse(result["predictive_training_eligible"])
        self.assertNotIn("PRIVATE_SENTINEL",json.dumps(result))
        self.assertNotIn("fictional-private",json.dumps(result))
    def test_rejection(self):
        for field,value in (("tag",["compiled"]),("awards",[]),("date","2027-01-01T00:00:00Z")):
            d=self.fixture();d["releases"][0][field]=value
            with self.assertRaises(ValueError):profile(json.dumps(d).encode())
        d=self.fixture();d["releases"].append(d["releases"][0])
        with self.assertRaises(ValueError):profile(json.dumps(d).encode())
        for raw in (b'{"version":"1.1","version":"1.1"}',b'{"x":NaN}'):
            with self.assertRaises(ValueError):profile(raw)
    def test_preserved_aggregate_reconciles(self):
        p=Path("docs/research/scotland-tender-snapshot-2026-12-14.json")
        d=json.loads(p.read_text())
        self.assertEqual(sum(d["release_day_counts"].values()),d["notice_count"])
        self.assertEqual(sum(d["methods"].values()),d["notice_count"])
        self.assertEqual(sum(x["notices"] for x in d["categories"].values()),d["notice_count"])
        self.assertEqual(sum(x["valued"] for x in d["categories"].values()),d["reported_gbp_values"])
        self.assertEqual(sum(Decimal(x["gbp_total"]) for x in d["categories"].values()),Decimal(d["reported_gbp_sum"]))
        self.assertEqual(Decimal(d["reported_gbp_sum"])-Decimal(d["largest_reported_gbp_value"]),Decimal(d["reported_gbp_sum_excluding_largest"]))
        self.assertEqual(d["quality"]["missing_or_invalid_gbp_value"]+d["reported_gbp_values"],d["notice_count"])
        self.assertEqual(d["predictive_labelled_processes"],0)
