import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from procurement.competition_demo import fixture,CUTOFF
from procurement.cohort_study import metadata
from procurement.source import schema_inventory
from procurement.network import analyse_network
from procurement.frozen_revalidation import verify

class FrozenRevalidationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        rows=fixture()[0]["releases"]
        self.packages=[{"releases":rows[:5]},{"releases":rows[5:]}]
        self.paths=[];pages=[]
        for i,p in enumerate(self.packages,1):
            raw=json.dumps(p).encode()
            path=Path(self.temp.name)/f"private-{i}.json";path.write_bytes(raw)
            self.paths.append(path)
            pages.append({"page":i,"sha256":hashlib.sha256(raw).hexdigest(),
                          "bytes":len(raw),"release_count":len(p["releases"])})
        network=analyse_network(self.packages,CUTOFF)
        rows=network.pop("identity_diagnostics")
        day=CUTOFF[:10]
        self.expected={"day":day,"acquisition":{"pages":pages},
                       "metadata":metadata(self.packages,day),"schema":schema_inventory(self.packages),
                       "network":network}
        self.identity={"day":day,"source_page_sha256":[p["sha256"] for p in pages],
                       "identity_diagnostics":rows}

    def test_exact_bytes_allow_review_only_diagnostics(self):
        with patch("urllib.request.urlopen",side_effect=AssertionError("no network")), patch("urllib.request.build_opener",side_effect=AssertionError("no network")):
            d=verify(self.paths,self.expected,self.identity)
        self.assertTrue(d["baseline_reproduced"])
        self.assertTrue(d["identity_reproduced"])
        self.assertEqual(d["matched_pages"],2)
        self.assertEqual(d["competition"]["accepted_processes"],8)
        self.assertNotIn("fiction-",json.dumps(d))
        self.assertNotIn("private-",json.dumps(d))

    def test_wrong_order_missing_page_or_changed_bytes_rejected(self):
        for paths in (self.paths[::-1],self.paths[:1]):
            with self.assertRaises(ValueError):verify(paths,self.expected,self.identity)
        self.paths[0].write_bytes(self.paths[0].read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError,"Page bytes"):verify(self.paths,self.expected,self.identity)

    def test_changed_baseline_or_identity_rejected(self):
        e=copy.deepcopy(self.expected)
        e["network"]["baseline"]["included_awards"]+=1
        with self.assertRaisesRegex(ValueError,"network aggregate"):verify(self.paths,e,self.identity)
        i=copy.deepcopy(self.identity)
        i["identity_diagnostics"][0]["award_count"]+=1
        with self.assertRaisesRegex(ValueError,"Identity aggregate"):verify(self.paths,self.expected,i)
        i=copy.deepcopy(self.identity);i["source_page_sha256"].reverse()
        with self.assertRaisesRegex(ValueError,"fingerprints"):verify(self.paths,self.expected,i)
