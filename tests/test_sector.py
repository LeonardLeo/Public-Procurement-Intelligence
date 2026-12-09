import unittest
from procurement.sector import division,tender_metrics,study
from procurement.wider_study import DAYS
from test_core import r
def cpv(code):return {"classification":{"scheme":"CPV","id":code}}
class SectorTests(unittest.TestCase):
    def test_single_division(self):
        self.assertEqual(division({"items":[cpv("45000000"),cpv("45200000-9")]}),"45")
    def test_multiple_divisions(self):
        self.assertEqual(division({"items":[cpv("45000000"),cpv("72000000")]}),"multiple")
    def test_partial_classification(self):
        self.assertEqual(division({"items":[cpv("45000000"),{}]}),"incomplete")
    def test_tenderers_missing_not_zero(self):
        for n,expected in [(None,"missing"),(0,"zero"),(1,"one"),(2,"two_or_more"),(True,"invalid"),(-1,"invalid")]:
            self.assertEqual(tender_metrics({"numberOfTenderers":n})["tenderers"],expected)
    def test_negative_duration(self):
        self.assertEqual(tender_metrics({"tenderPeriod":{"startDate":"2024-01-02T00:00:00Z","endDate":"2024-01-01T00:00:00Z"}})["duration"],"negative")
    def test_no_future_context(self):
        a=r();b=r("b",day="2024-01-02");b["awards"]=[];b["tender"]={"items":[cpv("45000000")]}
        d=study([{"releases":[a,b]}],"2024-01-03T00:00:00Z")
        self.assertEqual(d["award_sectors"][0]["cpv_division"],"missing")
    def test_reconciliation(self):
        a=r();a["tender"]={"items":[cpv("45000000")],"procurementMethod":"open","numberOfTenderers":1}
        d=study([{"releases":[a]}],"2024-01-03T00:00:00Z")
        self.assertEqual(d["award_sectors"][0]["value"],"100")
        self.assertEqual(d["tender_fields"]["tenderers"],{"one":1})
    def test_predeclared_dates(self):
        self.assertEqual(len(DAYS),12);self.assertEqual(DAYS[0],"2024-01-01");self.assertEqual(DAYS[-1],"2024-12-02")

    def test_older_tie_superseded_by_new_explicit_tender(self):
        a=r();b=r("b");c=r("c",day="2024-01-02")
        for release,count in ((a,1),(b,2),(c,3)):
            release["awards"]=[]
            release["tender"]={"numberOfTenderers":count}
        for releases in ([a,b,c],[c,b,a]):
            d=study([{"releases":releases}],"2024-01-03T00:00:00Z")
            self.assertEqual(d["explicit_tender_processes"],1)
            self.assertEqual(d["ambiguous_tender_processes"],0)
            self.assertEqual(d["tender_fields"]["tenderers"],{"two_or_more":1})

    def test_latest_tie_still_withheld(self):
        a=r();b=r("b",day="2024-01-02");c=r("c",day="2024-01-02")
        for release in (a,b,c):
            release["awards"]=[]
            release["tender"]={"numberOfTenderers":1}
        d=study([{"releases":[a,b,c]}],"2024-01-03T00:00:00Z")
        self.assertEqual(d["explicit_tender_processes"],0)
        self.assertEqual(d["ambiguous_tender_processes"],1)
        self.assertEqual(d["tender_fields"]["tenderers"],{})

    def test_missing_later_tender_does_not_resolve_tie(self):
        a=r();b=r("b");c=r("c",day="2024-01-02")
        for release in (a,b,c):release["awards"]=[]
        a["tender"]={"numberOfTenderers":1}
        b["tender"]={"numberOfTenderers":2}
        d=study([{"releases":[a,b,c]}],"2024-01-03T00:00:00Z")
        self.assertEqual(d["ambiguous_tender_processes"],1)
