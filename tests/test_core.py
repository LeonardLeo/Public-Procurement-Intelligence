import unittest
from procurement.core import analyse
def r(rid="a",amount=100,currency="GBP",status="active",day="2024-01-01",suppliers=None,ocid="demo-1",aid="award-1"):
    return {"ocid":ocid,"id":rid,"date":day+"T12:00:00Z","awards":[{"id":aid,"status":status,"value":{"amount":amount,"currency":currency},"suppliers":suppliers if suppliers is not None else [{"id":"s","identifier":{"scheme":"DEMO","id":"s1"}}]}]}
def run(*releases,cutoff="2024-12-31T23:59:59Z"):
    return analyse([{"releases":list(releases)}],cutoff)
class CoreTests(unittest.TestCase):
    def test_revision_and_duplicate(self):
        a=r();b=r("b",150,day="2024-01-02");d=run(a,a,b)
        self.assertEqual(d["included_awards"],1);self.assertEqual(d["currency_summary"]["GBP"]["observed_award_value"],"150");self.assertEqual(d["inventory"]["exact_duplicate"],1)
    def test_cutoff(self):
        self.assertEqual(run(r(),r("b",150,day="2025-01-01"))["currency_summary"]["GBP"]["observed_award_value"],"100")
    def test_cancellation(self):
        self.assertEqual(run(r(),r("b",status="cancelled",day="2024-01-02"))["included_awards"],0)
    def test_conflicting_release(self):
        d=run(r(),r(amount=400));self.assertEqual(d["inventory"]["conflicting_release_keys"],1);self.assertEqual(d["included_awards"],0)
    def test_conflict_quarantines_older_observation(self):
        d=run(r(),r("b",150,day="2024-01-02"),r("b",200,day="2024-01-02"));self.assertEqual(d["included_awards"],0);self.assertEqual(d["inventory"]["quarantined_processes"],1)
    def test_joint_award_no_double_count(self):
        d=run(r(suppliers=[{"identifier":{"scheme":"DEMO","id":"s1"}},{"identifier":{"scheme":"DEMO","id":"s2"}}]));s=d["currency_summary"]["GBP"];self.assertEqual(s["observed_award_value"],"100");self.assertEqual(s["allocated_single_supplier_value"],"0");self.assertIsNone(s["hhi_allocated_subset"])
    def test_currency_separation(self):
        self.assertEqual(set(run(r(),r("b",150,"EUR",ocid="demo-2"))["currency_summary"]),{"GBP","EUR"})
    def test_unresolved_identity(self):
        self.assertEqual(run(r(suppliers=[{"id":"unknown","name":"Same Name"}]))["quality_flags"]["unallocated_supplier_award"],1)
    def test_bad_value(self):
        for a in [-1,True,"NaN",None]:self.assertEqual(run(r(amount=a))["included_awards"],0)
    def test_same_time_revision_ambiguity(self):
        self.assertEqual(run(r(),r("b",200))["quality_flags"]["ambiguous_award_history"],1)
    def test_award_key_scoped_to_process(self):
        self.assertEqual(run(r(),r(ocid="demo-2"))["included_awards"],2)
    def test_exact_hhi(self):
        self.assertEqual(run(r(),r("b",100,ocid="demo-2",suppliers=[{"identifier":{"scheme":"DEMO","id":"s2"}}]))["currency_summary"]["GBP"]["hhi_allocated_subset"],.5)
    def test_timezone_required(self):
        with self.assertRaises(ValueError):run(r(),cutoff="2024-12-31")
    def test_malformed_update_does_not_fall_back(self):
        a=r("b",day="2024-01-02");a["awards"]={}
        self.assertEqual(run(r(),a)["included_awards"],0)
    def test_conflicting_supplier_identifiers(self):
        a=r();a["parties"]=[{"id":"s","identifier":{"scheme":"DEMO","id":"other"}}]
        self.assertEqual(run(a)["currency_summary"]["GBP"]["allocated_single_supplier_value"],"0")
    def test_missing_awards_field_preserves_explicit_observation(self):
        a=r("b",day="2024-01-02");a.pop("awards")
        self.assertEqual(run(r(),a)["currency_summary"]["GBP"]["observed_award_value"],"100")
if __name__=="__main__":unittest.main()
