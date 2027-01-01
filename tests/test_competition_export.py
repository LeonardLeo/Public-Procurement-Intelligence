import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from procurement.competition_export import export
from procurement.competition_demo import fixture,CUTOFF

class CompetitionExportTests(unittest.TestCase):
    def test_local_only_and_byte_fingerprint(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"secret-filename.json"
            raw=json.dumps(fixture()[0]).encode()
            path.write_bytes(raw)
            with patch("urllib.request.urlopen",side_effect=AssertionError("network forbidden")):
                result=export([path],CUTOFF)
            self.assertEqual(result["kind"],"local_unverified_aggregate")
            self.assertEqual(result["inputs"][0]["sha256"],hashlib.sha256(raw).hexdigest())
            self.assertNotIn("secret-filename",json.dumps(result))
            self.assertNotIn("fiction-",json.dumps(result))
            self.assertEqual(result["experimental_financial_projection"]["kind"],"experimental_financial_projection_comparison")
    def test_bad_inputs_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.json"
            for raw in (b'{"releases":[],"releases":[]}',b'{"releases":[NaN]}',b'{"releases":{}}',b'[]'):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):export([p],CUTOFF)
    def test_repeated_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a.json";b=Path(d)/"b.json"
            a.write_text('{"releases":[]}');b.write_bytes(a.read_bytes())
            with self.assertRaisesRegex(ValueError,"Repeated"):export([a,b],CUTOFF)
    def test_bounds_and_timezone(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.json";p.write_text('{"releases":[]}')
            for paths,cutoff in [([],CUTOFF),([p]*13,CUTOFF),([p],"2024-01-01")]:
                with self.assertRaises(ValueError):export(paths,cutoff)
            with patch("procurement.competition_export.MAX_BYTES",4):
                with self.assertRaisesRegex(ValueError,"byte budget"):export([p],CUTOFF)
