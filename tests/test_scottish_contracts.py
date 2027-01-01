import copy
import unittest
from procurement.scottish_contracts import analyse_contracts

class ScottishContractTests(unittest.TestCase):
    def fixture(self):
        return {"ocid":"private-process","id":"r1","date":"2024-02-01T00:00:00Z","awards":[{"id":"a","suppliers":[{"id":"private-supplier"}]}],"contracts":[{"id":"c","awardID":"a","status":"active","value":{"amount":12.34,"currency":"GBP"}}]}
    def run_rows(self,rows):
        return analyse_contracts([{"releases":rows}],"2024-05-01T00:00:00Z")
    def test_missing_award_status_is_not_inferred(self):
        d=self.run_rows([self.fixture()])
        self.assertEqual(d["linked_award_status"],{"missing_or_other":1})
        self.assertEqual(d["currency_summary"]["GBP"]["observed_contract_value"],"12.34")
        self.assertEqual(d["supplier_reference_counts"],{"unresolved":1})
        self.assertNotIn("private",str(d))
    def test_duplicate_contract_withheld(self):
        r=self.fixture();r["contracts"].append(copy.deepcopy(r["contracts"][0]))
        d=self.run_rows([r])
        self.assertEqual(d["counts"]["ambiguous_or_malformed"],1)
        self.assertEqual(d["currency_summary"],{})
    def test_latest_revision_not_added(self):
        r=self.fixture();s=copy.deepcopy(r);s.update(id="r2",date="2024-03-01T00:00:00Z")
        s["contracts"][0]["value"]["amount"]=20
        self.assertEqual(self.run_rows([r,s])["currency_summary"]["GBP"]["observed_contract_value"],"20")
    def test_duplicate_award_link_withheld(self):
        r=self.fixture();r["awards"].append(copy.deepcopy(r["awards"][0]))
        self.assertEqual(self.run_rows([r])["counts"]["active_without_unique_same_release_award"],1)
    def test_invalid_currency_withheld(self):
        r=self.fixture();r["contracts"][0]["value"]["currency"]="gbp"
        self.assertEqual(self.run_rows([r])["counts"]["linked_active_missing_or_invalid_value"],1)
    def test_inactive_contract_withheld(self):
        r=self.fixture();r["contracts"][0]["status"]="cancelled"
        self.assertEqual(self.run_rows([r])["counts"]["not_explicitly_active"],1)
