import json
import unittest
from decimal import Decimal
from procurement.identity import status,supplier_status
from procurement.network import analyse_network
from test_core import r

class IdentityTests(unittest.TestCase):
    def test_fixed_reason_categories(self):
        embedded={"identifier":{"scheme":"DEMO","id":"private-id"}}
        reference={"id":"local-id"}
        party={"id":"local-id","identifier":{"scheme":"DEMO","id":"private-id"}}
        release={"parties":[party]}
        for value,expected in [
            (None,"missing_party"),(5,"invalid_party"),({},"no_explicit_identifier"),
            ({"id":"unknown"},"unmatched_party_reference"),
            ({"identifier":{"scheme":"DEMO"}},"invalid_or_missing_identifier"),
            (embedded,"resolved_embedded"),(reference,"resolved_reference"),
            (party,"resolved_agreement"),
            ({"id":"local-id","identifier":{"scheme":"OTHER","id":"private-id"}},"conflicting_identifiers")
        ]:
            with self.subTest(expected=expected):self.assertEqual(status(value,release),expected)

    def test_supplier_list_boundaries(self):
        for value,expected in [(None,"invalid_supplier_list"),([],"empty_supplier_list"),([{},{}],"multiple_supplier_entries"),([None],"missing_party")]:
            self.assertEqual(supplier_status(value,{}),expected)

    def test_conflict_between_referenced_candidates(self):
        party={"id":"local"}
        release={"parties":[{"id":"local","identifier":{"scheme":"A","id":"1"}},{"id":"local","identifier":{"scheme":"A","id":"2"}}]}
        self.assertEqual(status(party,release),"conflicting_identifiers")

    def test_identical_candidates_are_not_conflicts(self):
        p={"id":"local","identifier":{"scheme":"A","id":"1"}}
        self.assertEqual(status(p,{"parties":[p,p]}),"resolved_agreement")

    def test_aggregate_reconciles_by_currency_and_never_exports_identity(self):
        a=r(amount=100);a["buyer"]={"identifier":{"scheme":"DEMO","id":"SECRET-BUYER"}}
        b=r(ocid="demo-2",amount=50);b["awards"][0]["suppliers"]=[{"id":"SECRET-REFERENCE"}]
        c=r(ocid="demo-3",amount=20,currency="EUR")
        d=r(ocid="demo-4",amount=0)
        result=analyse_network([{"releases":[a,b,c,d]}],"2024-12-31T23:59:59Z")
        rows=result["identity_diagnostics"]
        self.assertEqual(sum(x["award_count"] for x in rows),4)
        for currency,total in [("GBP",150),("EUR",20)]:
            self.assertEqual(sum(Decimal(x["value"]) for x in rows if x["currency"]==currency),Decimal(total))
        self.assertTrue(any(x["supplier_status"]=="unmatched_party_reference" for x in rows))
        self.assertNotIn("SECRET",json.dumps(rows))
        self.assertNotIn("demo-",json.dumps(rows))

    def test_empty_network(self):
        self.assertEqual(analyse_network([{"releases":[]}],"2024-12-31T23:59:59Z")["identity_diagnostics"],[])
