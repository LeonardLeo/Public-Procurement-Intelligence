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
            a=collect(path,fetch,pause=lambda _:None,max_windows=12)
            self.assertEqual(len(a["cohorts"]),1);self.assertEqual(a["stop"]["reason"],"http_429")
            calls.clear()
            def resumed(day):calls.append(day);return [{"releases":[]}],{}
            with self.assertRaisesRegex(ValueError,"explicit reviewed resume"):
                collect(path,resumed,pause=lambda _:None,max_windows=12)
            self.assertEqual(calls,[])
            b=collect(path,resumed,pause=lambda _:None,max_windows=12,resume_after_stop=True)
            self.assertEqual(calls,list(DAYS[1:]));self.assertEqual(len(b["cohorts"]),12)
    def test_bad_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.json";p.write_text('{"protocol":"other"}')
            with self.assertRaises(ValueError):collect(p)

    def test_budget_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json";calls=[]
            def fetch(day):
                calls.append(day);return [{"releases":[]}],{"requested_day":day}
            a=collect(path,fetch,pause=lambda _:None,max_windows=2)
            self.assertEqual(calls,list(DAYS[:2]))
            self.assertEqual(a["stop"]["reason"],"window_budget")
            b=collect(path,fetch,pause=lambda _:None,max_windows=1)
            self.assertEqual(calls,list(DAYS[:3]))
            self.assertEqual(len(b["cohorts"]),3)

    def test_tamper_rejected_before_fetch(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json"
            collect(path,lambda day:([{"releases":[]}],{}),max_windows=1)
            report=json.loads(path.read_text())
            report["cohorts"][0]["metadata"]["tampered"]=1
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,"integrity"):
                collect(path,lambda day:self.fail("unexpected fetch"))

    def test_active_lock_refuses_second_writer(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json";lock=path.with_name("a.json.lock")
            lock.write_text("another writer")
            with self.assertRaises(FileExistsError):
                collect(path,lambda day:self.fail("unexpected fetch"))
            self.assertEqual(lock.read_text(),"another writer")

    def test_validation_failure_preserves_previous_cohort(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json"
            def fetch(day):
                if day==DAYS[1]:raise ValueError("malformed package")
                return [{"releases":[]}],{}
            with self.assertRaises(ValueError):
                collect(path,fetch,pause=lambda _:None,max_windows=12)
            report=json.loads(path.read_text())
            self.assertEqual(len(report["cohorts"]),1)
            self.assertEqual(report["stop"],{"day":DAYS[1],"reason":"validation_error"})
            self.assertFalse(path.with_name("a.json.lock").exists())

    def test_completed_checkpoint_does_not_fetch(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json"
            collect(path,lambda day:([{"releases":[]}],{}),pause=lambda _:None,max_windows=12)
            result=collect(path,lambda day:self.fail("unexpected fetch"))
            self.assertEqual(result["stop"]["reason"],"all_planned_windows_retrieved")

    def test_invalid_budget_does_not_fetch(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json"
            for budget in (0,13,True,1.5):
                with self.assertRaises(ValueError):
                    collect(path,lambda day:self.fail("unexpected fetch"),max_windows=budget)

    def test_duplicate_json_keys_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.json"
            path.write_text('{"protocol":"a","protocol":"b"}')
            with self.assertRaisesRegex(ValueError,"Duplicate"):
                collect(path,lambda day:self.fail("unexpected fetch"))

    def test_default_only_one_window(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def fetch(day):
                calls.append(day);return [{"releases":[]}],{}
            result=collect(Path(d)/"a.json",fetch,pause=lambda _:None)
            self.assertEqual(calls,[DAYS[0]])
            self.assertEqual(result["stop"]["reason"],"window_budget")
