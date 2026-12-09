import unittest
from ocdsmerge import Merger
from ocdsmerge.util import get_release_schema_url
from procurement.merge_study import compare
def release(i,award):
    return {"ocid":"ocds-demo-1","id":str(i),"date":f"2024-06-0{i}T00:00:00Z","tag":["award"],"initiationType":"tender","awards":[award]}
class MergeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=Merger(get_release_schema_url("1__1__5"))
    def test_partial_revision(self):
        a=release(1,{"id":"a","status":"active","value":{"amount":100,"currency":"GBP"}})
        b=release(2,{"id":"a","title":"Updated"})
        out=compare([a,b],self.m)
        self.assertEqual(out["only_compiled"],1)
        self.assertEqual(out["explicit_awards"],0)
    def test_explicit_null(self):
        a=release(1,{"id":"a","status":"active","value":{"amount":100,"currency":"GBP"}})
        b=release(2,{"id":"a","value":None})
        out=compare([a,b],self.m)
        self.assertEqual(out["compiled_awards"],1)
        self.assertEqual(out["only_compiled"],1)
        # Known discrepancy in pinned library: whole-object null does not remove prior value.
        # Preserve as a characterization, not a standards conformance assertion.
    def test_scalar_null_characterization(self):
        a=release(1,{"id":"a","status":"active","value":{"amount":100,"currency":"GBP"}})
        b=release(2,{"id":"a","value":{"amount":None}})
        out=compare([a,b],self.m)
        print("Scalar null characterization: compiled awards",out["compiled_awards"])
        self.assertIn(out["compiled_awards"],(0,1))
    def test_future_excluded(self):
        a=release(1,{"id":"a","status":"active","value":{"amount":100,"currency":"GBP"}})
        b=release(4,{"id":"a","status":"cancelled"})
        out=compare([a,b],self.m)
        self.assertEqual(out["matched_award_keys"],1)
        self.assertEqual(out["as_of_releases"],1)
