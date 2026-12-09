import unittest,tempfile
from pathlib import Path
from urllib.error import HTTPError
from procurement.wider_study import collect,DAYS
class CheckpointTests(unittest.TestCase):
    def test_stop_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json";calls=[]
            def fetch(day):
                calls.append(day)
                if day==DAYS[1]:raise HTTPError("https://example.test",429,"",{},None)
                return [{"releases":[]}],{}
            a=collect(path,fetch,pause=lambda _:None)
            self.assertEqual(len(a["cohorts"]),1);self.assertEqual(a["stop"]["reason"],"http_429")
            calls.clear()
            def resumed(day):calls.append(day);return [{"releases":[]}],{}
            b=collect(path,resumed,pause=lambda _:None)
            self.assertEqual(calls,list(DAYS[1:]));self.assertEqual(len(b["cohorts"]),12)
    def test_bad_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.json";p.write_text('{"protocol":"other"}')
            with self.assertRaises(ValueError):collect(p)
