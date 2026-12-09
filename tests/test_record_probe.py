import unittest
from procurement.record_probe import selection,record_url,record_releases,inspect_history
class RecordTests(unittest.TestCase):
    def test_sample_no_replacement(self):
        p={"releases":[{"ocid":str(i),"tag":["awardUpdate","award"]} for i in range(10)]}
        s=selection([p]);self.assertEqual(len(s),8);self.assertEqual(len(set(x[1] for x in s)),8)
        self.assertEqual(s,selection([{"releases":list(reversed(p["releases"]))}]))
    def test_path_boundary(self):
        for x in ("../a","https://example.org","a?x=1","a/b",""):
            with self.assertRaises(ValueError):record_url(x)
    def test_mismatched_process(self):
        with self.assertRaises(ValueError):record_releases({"records":[{"ocid":"b","releases":[{"ocid":"b"}]}]},"a")
    def test_record_inventory(self):
        r={"ocid":"a","date":"2024-06-01T00:00:00Z"}
        self.assertEqual(record_releases({"records":[{"ocid":"a","releases":[r]}]},"a"),[r])
    def test_partial_revision_and_cutoff(self):
        r=[{"date":"2024-06-01T00:00:00Z","awards":[{"id":"a","status":"active","value":{"amount":1}}]},
           {"date":"2024-06-02T00:00:00Z","awards":[{"id":"a","status":"active"}]},
           {"date":"2024-06-04T00:00:00Z","awards":[{"id":"a","status":"cancelled"}]}]
        d=inspect_history(r);self.assertEqual(d["future_releases"],1);self.assertEqual(d["repeated_award_keys"],1);self.assertEqual(d["previously_present_then_omitted_value"],1)
if __name__=="__main__":unittest.main()
