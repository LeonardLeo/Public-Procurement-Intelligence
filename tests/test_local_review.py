import unittest,json
from test_core import r
from procurement.local_review import build_ledger
class ReviewTests(unittest.TestCase):
    def test_minimal_export(self):
        a=r();a["buyer"]={"name":"Sensitive name","contactPoint":{"email":"private@example.test"}}
        a["awards"][0]["description"]="Sensitive detail"
        d=build_ledger([{"releases":[a]}],"2024-12-31T23:59:59Z")
        text=json.dumps(d)
        for s in ("Sensitive name","private@example.test","Sensitive detail"):self.assertNotIn(s,text)
        self.assertEqual(d["observations"][0]["review_reasons"],["buyer_identifier_unresolved"])
        self.assertEqual(len(d["histories"]["demo-1"]),1)
    def test_cutoff_history(self):
        a=r();b=r("b",day="2025-01-01")
        d=build_ledger([{"releases":[a,b]}],"2024-12-31T23:59:59Z")
        self.assertEqual(len(d["histories"]["demo-1"]),1)
        self.assertEqual(d["baseline"]["inventory"]["after_cutoff"],1)
    def test_conflict_quarantine(self):
        d=build_ledger([{"releases":[r(),r(amount=999)]}],"2024-12-31T23:59:59Z")
        self.assertEqual(d["histories"],{})
        self.assertEqual(d["observations"],[])

    def test_strict_package_reader(self):
        from pathlib import Path
        import tempfile
        from procurement.local_review import read_packages
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a.json";b=Path(d)/"b.json"
            for raw in ('{"releases":[],"releases":[]}','{"releases":[NaN]}','{"releases":null}'):
                a.write_text(raw)
                with self.assertRaises(ValueError):read_packages([a])
            a.write_text('{"releases":[]}');b.write_bytes(a.read_bytes())
            with self.assertRaisesRegex(ValueError,"Repeated"):read_packages([a,b])
            with self.assertRaisesRegex(ValueError,"regular"):read_packages([Path(d)])
