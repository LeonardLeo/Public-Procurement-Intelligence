import json,unittest
from urllib.error import HTTPError,URLError
from scripts.scotland_pilot import run,PLAN,inspect
from scripts.predictive_check import fixture
class ScotlandPilotTests(unittest.TestCase):
    def test_two_requests_only_and_separate_counts(self):
        calls=[];pauses=[]
        p=fixture()[0]
        p["version"]="1.1"
        p["releases"][0]["contactPoint"]={"email":"PRIVATE_SENTINEL"}
        raw=json.dumps(p).encode()
        def get(url):calls.append(url);return raw
        result=run(get,pauses.append)
        self.assertEqual(calls,[u for _,u in PLAN]);self.assertEqual(pauses,[10])
        self.assertEqual([x["status"] for x in result["attempts"]],["observed","observed"])
        self.assertEqual(result["attempts"][0]["processes"],360)
        self.assertNotIn("PRIVATE_SENTINEL",json.dumps(result))
        self.assertNotIn("fiction-model",json.dumps(result))
    def test_stop_at_first_access_error(self):
        for error in (HTTPError(PLAN[0][1],429,"",{},None),HTTPError(PLAN[0][1],403,"",{},None),URLError("offline")):
            calls=[]
            def get(url):calls.append(url);raise error
            report=run(get,lambda _:self.fail("Unexpected wait"))
            self.assertEqual(len(calls),1)
            self.assertEqual(len(report["attempts"]),1)
    def test_invalid_envelope_stops(self):
        report=run(lambda _:b'{"releases":[]}',lambda _:self.fail("Unexpected wait"))
        self.assertEqual(report["attempts"],[{"sample":"documented_family","status":"format_or_budget_stop"}])
    def test_record_package_and_link_rejection(self):
        rows=fixture()[0]["releases"][:2]
        record={"ocid":rows[0]["ocid"],"releases":rows,"compiledRelease":{}}
        report=inspect(json.dumps({"version":"1.1","records":[record]}).encode())
        self.assertEqual(report["kind"],"record_package")
        self.assertEqual(report["reference_counts"],{"compiledRelease":1})
        record["releases"]=[{"url":"https://example.invalid"}]
        with self.assertRaises(ValueError):inspect(json.dumps({"records":[record]}).encode())
