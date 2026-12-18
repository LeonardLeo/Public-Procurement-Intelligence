import json
import unittest
from decimal import Decimal
from procurement.competition import study_competition,duration_band
from procurement.competition_demo import fixture,report,CUTOFF,release,tender
from procurement.core import analyse

class CompetitionTests(unittest.TestCase):
    def test_hand_calculated_process_denominators(self):
        d=report()["competition"]
        self.assertEqual(d["accepted_processes"],8)
        self.assertEqual(d["process_coverage"],{"ambiguous_latest_tender":1,"invalid_explicit_tender":1,"no_explicit_tender":1,"observed_tender_object":5})
        self.assertEqual(d["reported_tenderer_count_processes"],3)
        self.assertEqual(d["reporting_fraction_all_processes"],3/8)
        rows={r["method"]:r for r in d["method_rows"]}
        self.assertEqual(rows["open"]["process_count"],2)
        self.assertEqual(rows["open"]["one_fraction_of_reported"],0)
        self.assertEqual(rows["limited"]["count_categories"],{"zero":1})
        self.assertIsNone(rows["direct"]["one_fraction_of_reported"])
        self.assertEqual(rows["selective"]["count_categories"],{"invalid":1})
        self.assertEqual(rows["not_observed"]["process_count"],3)
    def test_monetary_oracle_and_distinct_context(self):
        d=report()["competition"]
        self.assertEqual(d["included_awards"],7)
        gbp=[r for r in d["award_context"] if r["currency"]=="GBP"]
        self.assertEqual(sum(Decimal(r["value"]) for r in gbp),Decimal(700))
        self.assertEqual(sum(Decimal(r["allocated_value"]) for r in gbp),Decimal(400))
        self.assertEqual(sum(r["award_count"] for r in gbp),6)
        self.assertEqual(next(r["value"] for r in gbp if r["method"]=="open" and r["tenderers"]=="one"),"100")
        self.assertEqual(next(r["value"] for r in gbp if r["method"]=="not_observed"),"100")
        self.assertEqual(d["currency_summary"]["EUR"]["observed_award_value"],"50")
    def test_duration_oracle_and_boundaries(self):
        self.assertEqual(report()["competition"]["duration_bands"],{"7_to_under_30":2,"under_7":2,"zero":1})
        for x,expected in [(0,"zero"),(0.5,"under_7"),(7,"7_to_under_30"),(30,"30_to_under_90"),(90,"90_or_more")]:
            self.assertEqual(duration_band(x),expected)
    def test_empty_has_no_rates(self):
        d=study_competition([{"releases":[]}],CUTOFF)
        self.assertEqual(d["accepted_processes"],0)
        self.assertIsNone(d["reporting_fraction_all_processes"])
        self.assertEqual(d["award_context"],[])
    def test_invariant_to_release_order(self):
        p=fixture()
        expected=study_competition(p,CUTOFF)
        p[0]["releases"].reverse()
        self.assertEqual(study_competition(p,CUTOFF),expected)
    def test_cutoff_and_conflict_do_not_leak(self):
        a=release("a","a1",1,100,tender=tender("open",1,"45000000",1))
        b=release("a","a1",1,500,tender=tender("open",2,"45000000",1))
        c=release("c","c1",31,50,tender=tender("direct",1,"72000000",1))
        d=study_competition([{"releases":[a,b,c]}],"2024-01-20T23:59:59Z")
        self.assertEqual(d["accepted_processes"],0)
        self.assertEqual(d["included_awards"],0)
    def test_missing_tender_does_not_take_later_context(self):
        a=release("a","a1",1,100,include_tender=False)
        b=release("a","a2",2,tender=tender("open",1,"45000000",1))
        d=study_competition([{"releases":[a,b]}],CUTOFF)
        self.assertEqual(d["method_rows"][0]["method"],"open")
        self.assertEqual(d["award_context"][0]["method"],"not_observed")
    def test_demo_contains_no_identity_keys_or_release_ids(self):
        d=report()
        self.assertEqual(d["kind"],"synthetic_demonstration")
        raw=json.dumps(d)
        self.assertNotIn("fiction-",raw)
        self.assertNotIn('"ocid"',raw)
        self.assertNotIn('"S1"',raw)
        self.assertNotIn('"B1"',raw)
