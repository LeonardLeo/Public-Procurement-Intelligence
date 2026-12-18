import unittest,json,tempfile
from pathlib import Path
from copy import deepcopy
from test_core import r
from procurement.local_review import build_ledger
from procurement.review_server import project
class ReviewProjectionTests(unittest.TestCase):
    def fixture(self):
        a=r();a["buyer"]={"name":"do not publish"};return build_ledger([{"releases":[a]}],"2024-12-31T23:59:59Z")
    def test_projection_excludes_extra_fields(self):
        d=self.fixture();d["observations"][0]["contact"]="private@example.test"
        out=project(d)
        self.assertNotIn("private@example.test",json.dumps(out));self.assertEqual(out["summary"]["included_awards"],1)
    def test_mismatched_fingerprint(self):
        d=self.fixture();d["observations"][0]["release_sha256"]="0"*64
        with self.assertRaises(ValueError):project(d)
    def test_wrong_total(self):
        d=self.fixture();d["observations"][0]["amount"]="999"
        with self.assertRaises(ValueError):project(d)
    def test_future_history(self):
        d=self.fixture();d["histories"]["demo-1"][0]["date"]="2025-01-01T00:00:00Z"
        with self.assertRaises(ValueError):project(d)
    def test_duplicate_award(self):
        d=self.fixture();d["observations"].append(deepcopy(d["observations"][0]))
        with self.assertRaises(ValueError):project(d)
    def test_unsafe_identifier(self):
        d=self.fixture();d["observations"][0]["award_id"]="a@example.test"
        with self.assertRaises(ValueError):project(d)

    def test_wrong_allocated_total(self):
        d=self.fixture()
        d["baseline"]["currency_summary"]["GBP"]["allocated_single_supplier_value"]="0"
        with self.assertRaisesRegex(ValueError,"Allocated value"):project(d)
    def test_allocation_flag_tamper_with_consistent_reason(self):
        d=self.fixture()
        d["observations"][0]["supplier_allocated"]=False
        d["observations"][0]["review_reasons"].append("multiple_supplier_entries")
        with self.assertRaisesRegex(ValueError,"Allocated value"):project(d)

    def test_evidence_kind_explicit_and_unverified_default(self):
        d=self.fixture()
        self.assertEqual(project(d)["evidence_kind"],"local_unverified")
        d["evidence_kind"]="fictional_fixture"
        self.assertEqual(project(d)["evidence_kind"],"fictional_fixture")
        d["evidence_kind"]="verified_historical"
        with self.assertRaisesRegex(ValueError,"Unknown evidence kind"):project(d)
