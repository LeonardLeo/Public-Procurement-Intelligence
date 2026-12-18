import unittest,json
from procurement.financial_projection import compare,projection
from procurement.competition_demo import release,CUTOFF

def row(p,rid,day,patch):
    r=release(p,rid,day,include_tender=False)
    r["awards"]=patch
    return r

def award(**fields):
    return {"id":"a",**fields}

def base():
    return award(status="active",value={"amount":100,"currency":"GBP"})

def evaluate(*rows):
    return compare([{"releases":list(rows)}],CUTOFF)

class FinancialProjectionTests(unittest.TestCase):
    def test_omitted_status_and_amount_retained(self):
        d=evaluate(row("p","1",1,[base()]),row("p","2",2,[award(value={"currency":"GBP"})]))
        self.assertEqual(d["comparison_counts"],{"projection_only":1})
        self.assertEqual(d["currency_comparison"],{"GBP":{"explicit":"0","projection":"100"}})
    def test_whole_value_null_removes_prior_amount(self):
        a=row("p","1",1,[base()])
        b=row("p","2",2,[award(value=None)])
        c=row("p","3",3,[award(value={"currency":"GBP"})])
        self.assertEqual(evaluate(a,b,c)["projected_awards_in_comparison"],0)
    def test_scalar_null_removes_amount(self):
        d=evaluate(row("p","1",1,[base()]),row("p","2",2,[award(value={"amount":None})]))
        self.assertEqual(d["projected_awards_in_comparison"],0)
    def test_zero_amount_is_valid(self):
        d=evaluate(row("p","1",1,[award(status="active",value={"amount":0,"currency":"GBP"})]))
        self.assertEqual(d["comparison_counts"],{"equal":1})
    def test_currency_change_without_conversion(self):
        d=evaluate(row("p","1",1,[base()]),row("p","2",2,[award(value={"currency":"EUR"})]))
        self.assertEqual(d["withheld_reasons"],{"invalid_financial_patch":1})
        self.assertEqual(d["projected_awards_in_comparison"],0)
        e=evaluate(row("p","1",1,[base()]),row("p","2",2,[award(status="active",value={"currency":"EUR","amount":120})]))
        self.assertEqual(e["currency_comparison"],{"EUR":{"explicit":"120","projection":"120"}})
    def test_cancelled_status_is_not_eligible(self):
        d=evaluate(row("p","1",1,[base()]),row("p","2",2,[award(status="cancelled")]))
        self.assertEqual(d["projected_awards_in_comparison"],0)
    def test_ambiguous_timestamp_withholds_process(self):
        a=row("p","1",1,[base()])
        b=row("p","2",1,[award(status="cancelled")])
        d=evaluate(a,b)
        self.assertEqual(d["withheld_reasons"],{"ambiguous_award_timestamp":1})
        self.assertEqual(d,evaluate(b,a))
    def test_independent_awards_same_timestamp(self):
        b={"id":"b","status":"active","value":{"amount":20,"currency":"GBP"}}
        d=evaluate(row("p","1",1,[base()]),row("p","2",1,[b]))
        self.assertEqual(d["comparison_counts"],{"equal":2})
    def test_null_array_invalid_key_and_invalid_patch_withheld(self):
        for patch,reason in [(None,"invalid_or_null_award_array"),([{}],"invalid_award_key"),([award(value={"amount":True})],"invalid_financial_patch")]:
            d=evaluate(row("p","1",1,[base()]),row("p","2",2,patch))
            self.assertEqual(d["withheld_reasons"],{reason:1})
    def test_empty_array_does_not_delete(self):
        d=evaluate(row("p","1",1,[base()]),row("p","2",2,[]))
        self.assertEqual(d["comparison_counts"],{"equal":1})
    def test_process_isolation_and_cutoff(self):
        a=row("p","1",1,[base()])
        b=row("q","1",2,[award(status="active")])
        c=row("p","2",3,[award(status="cancelled")])
        d=compare([{"releases":[a,b,c]}],"2024-01-02T23:59:59Z")
        self.assertEqual(d["comparison_counts"],{"equal":1})
    def test_no_identifiers_exported(self):
        d=evaluate(row("secret-process","secret-release",1,[base()]))
        self.assertNotIn("secret-",json.dumps(d))
    def test_no_mutation(self):
        a=row("p","1",1,[base()]);b=row("p","2",2,[award(value={"amount":200})])
        before=json.dumps([a,b])
        evaluate(a,b)
        self.assertEqual(json.dumps([a,b]),before)

    def test_currency_removed_then_reintroduced_requires_fresh_amount(self):
        a=row("p","1",1,[base()])
        b=row("p","2",2,[award(value={"currency":None})])
        c=row("p","3",3,[award(value={"currency":"EUR"})])
        self.assertEqual(evaluate(a,b,c)["withheld_reasons"],{"invalid_financial_patch":1})
        c=row("p","3",3,[award(value={"currency":"EUR","amount":120})])
        self.assertEqual(evaluate(a,b,c)["currency_comparison"],{"EUR":{"explicit":"0","projection":"120"}})
    def test_preexisting_amount_without_currency_requires_fresh_amount(self):
        a=row("p","1",1,[award(status="active",value={"amount":100})])
        b=row("p","2",2,[award(value={"currency":"GBP"})])
        self.assertEqual(evaluate(a,b)["withheld_reasons"],{"invalid_financial_patch":1})
