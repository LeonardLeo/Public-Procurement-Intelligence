import unittest
from procurement.predictive import extract,partition,FEATURES
from scripts.predictive_check import fixture,ASOF,SPLIT
class PredictiveTests(unittest.TestCase):
    def test_temporal_split_and_features(self):
        rows,excluded=extract(fixture(),ASOF);a,b,p=partition(rows,SPLIT)
        self.assertEqual(len(a),240);self.assertGreaterEqual(len(b),30)
        self.assertFalse({rows[i]["process"] for i in a}&{rows[i]["process"] for i in b})
        self.assertEqual(len(rows[0]["x"]),len(FEATURES))
    def test_future_supplier_does_not_change_features(self):
        p=fixture();rows,_=extract(p,ASOF)
        p[0]["releases"][1]["awards"][0]["suppliers"]=[{"identifier":{"scheme":"DEMO","id":"other"}}]
        other,_=extract(p,ASOF)
        self.assertEqual([r["x"] for r in rows],[r["x"] for r in other])
    def test_missing_award_not_negative(self):
        p=fixture();p[0]["releases"].pop(1)
        _,excluded=extract(p,ASOF)
        self.assertEqual(excluded["no_observed_active_award"],1)
    def test_immature_window_and_duplicates(self):
        rows,excluded=extract(fixture(),"2024-02-01T00:00:00Z")
        self.assertFalse(rows);self.assertGreater(excluded["immature_horizon"],0)
        with self.assertRaises(ValueError):partition([],SPLIT)
        rows,_=extract(fixture(),ASOF)
        with self.assertRaisesRegex(ValueError,"overlap"):partition(rows+[rows[0]],SPLIT)

    def test_compiled_and_non_tender_snapshots_excluded(self):
        p=fixture();p[0]["releases"][0]["tag"]=["compiled"]
        p[0]["releases"][2]["tag"]=["tenderUpdate"]
        _,excluded=extract(p,ASOF)
        self.assertEqual(excluded["unknown_or_compiled_release_type"],1)
        self.assertEqual(excluded["no_tender"],1)
    def test_malformed_inventory_and_duplicate_award_keys(self):
        p=fixture();p[0]["releases"][0]["date"]="invalid"
        with self.assertRaisesRegex(ValueError,"Malformed release inventory"):extract(p,ASOF)
        p=fixture();award=p[0]["releases"][1]["awards"][0]
        p[0]["releases"][1]["awards"].append(dict(award))
        _,excluded=extract(p,ASOF)
        self.assertEqual(excluded["invalid_award_keys"],1)

    def test_unknown_release_tag_and_quarantine_reported(self):
        p=fixture();p[0]["releases"][0]["tag"]=["unknown"]
        duplicate=dict(p[0]["releases"][2]);duplicate["buyer"]={}
        p[0]["releases"].append(duplicate)
        _,excluded=extract(p,ASOF)
        self.assertEqual(excluded["unknown_or_compiled_release_type"],1)
        self.assertEqual(excluded["conflicting_release_process"],1)
