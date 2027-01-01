import unittest,threading
from http.client import HTTPConnection
from procurement.server import make_server
class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=make_server(0);cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start()
    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown();cls.s.server_close();cls.t.join()
    def request(self,path,host=None,extra=None):
        c=HTTPConnection("127.0.0.1",self.s.server_port,timeout=3)
        try:
            c.request("GET",path,headers={"Host":host or "localhost:"+str(self.s.server_port),**(extra or {})});r=c.getresponse();return r.status,r.getheaders(),r.read()
        finally:c.close()
    def test_aggregate(self):
        code,headers,data=self.request("/api/initial")
        self.assertEqual(code,200);self.assertIn(b"488714422.81",data)
        self.assertIn("Content-Security-Policy",dict(headers))
    def test_no_file_listing_or_traversal(self):
        for p in ("/docs/","/../README.md","/api/initial?x=1","/runs/page.json"):
            self.assertEqual(self.request(p)[0],404)
    def test_unapproved_host(self):
        self.assertEqual(self.request("/",host="external.example")[0],403)
    def test_fictional_competition_route(self):
        import json
        code,headers,data=self.request("/api/competition-demo")
        self.assertEqual(code,200)
        self.assertEqual(dict(headers)["Content-Type"],"application/json")
        self.assertEqual(dict(headers)["Cache-Control"],"no-store")
        d=json.loads(data)
        self.assertEqual(d["kind"],"synthetic_demonstration")
        self.assertEqual(d["competition"]["accepted_processes"],8)
        self.assertNotIn(b"fiction-",data)
        self.assertNotIn(b'"ocid"',data)
    def test_no_local_export_route(self):
        for p in ("/api/competition", "/api/competition-demo?file=runs/export.json",
                  "/api/competition-demo/../initial","/runs/wider-study.json"):
            self.assertEqual(self.request(p)[0],404)
        self.assertEqual(self.request("/api/competition-demo",host="external.example")[0],403)
    def test_competition_script_is_local(self):
        code,headers,data=self.request("/competition.js")
        self.assertEqual(code,200)
        self.assertIn(b"synthetic_demonstration",data)
    def test_fictional_lifecycle_route(self):
        import json
        code,headers,data=self.request("/api/lifecycle-demo")
        self.assertEqual(code,200)
        result=json.loads(data)
        self.assertEqual(result["kind"],"synthetic_lifecycle_demonstration")
        lifecycle=result["lifecycle"]
        self.assertEqual(lifecycle["accepted_processes"],3)
        self.assertEqual(lifecycle["contract_version_count"],4)
        self.assertEqual(lifecycle["contract_award_reference"],{"earlier_observed_key":1,"missing_or_invalid_award_reference":1,"not_observed_by_release":1,"same_release_unique_key":1})
        self.assertNotIn(b"fiction-",data)
        self.assertEqual(self.request("/api/lifecycle-demo?file=runs/export.json")[0],404)
        self.assertEqual(self.request("/api/lifecycle-demo",host="external.example")[0],403)
    def test_loopback_origin_boundary(self):
        for host in ("localhost","127.0.0.1:1","localhost:invalid","localhost.evil.test"):
            self.assertEqual(self.request("/api/initial",host=host)[0],403)
        for site in ("cross-site","same-site"):
            self.assertEqual(self.request("/api/initial",extra={"Sec-Fetch-Site":site})[0],403)
        code,headers,_=self.request("/api/initial",extra={"Sec-Fetch-Site":"same-origin"})
        self.assertEqual(code,200)
        self.assertEqual(dict(headers)["Cross-Origin-Resource-Policy"],"same-origin")
        self.assertEqual(dict(headers)["Referrer-Policy"],"no-referrer")
    def test_literal_route_only(self):
        for path in ("/api/initial?","/api/initial#","http://localhost/api/initial","/api/%69nitial"):
            self.assertEqual(self.request(path)[0],404)
    def test_scottish_aggregate_and_literal_boundaries(self):
        import json
        code,headers,body=self.request("/api/scottish-history")
        self.assertEqual(code,200)
        self.assertEqual(dict(headers)["Cache-Control"],"no-store")
        self.assertEqual(json.loads(body)["publisher_study"],"scottish_declared_eu_extension")
        for key in (b'"ocid"',b'"release_id"',b'"suppliers"',b'"parties"'):
            self.assertNotIn(key,body)
        for path in ("/api/scottish-history?year=2024","/api/scottish-history/","/docs/research/scottish-history-2024-2025.json","/private-input/"):
            self.assertEqual(self.request(path)[0],404)
        self.assertEqual(self.request("/api/scottish-history",extra={"Sec-Fetch-Site":"cross-site"})[0],403)
        self.assertEqual(self.request("/scottish")[0],200)
        self.assertEqual(self.request("/scottish.js")[0],200)

    def test_scottish_tamper_fails_closed(self):
        from unittest.mock import patch
        with patch("procurement.server.SCOTTISH_SHA256","0"*64):
            self.assertEqual(self.request("/api/scottish-history")[0],503)

    def test_all_frozen_report_routes_fail_closed(self):
        from unittest.mock import patch
        from procurement.server import FROZEN_SHA256
        for route in FROZEN_SHA256:
            self.assertEqual(self.request(route)[0],200)
            with self.subTest(route=route),patch.dict(FROZEN_SHA256,{route:"0"*64}):
                status,_,data=self.request(route)
                self.assertEqual(status,503)
                self.assertNotIn(b"workflow_run",data)

    def test_scottish_derived_summary_preserves_boundary(self):
        import json
        from unittest.mock import patch
        code,_,data=self.request("/api/scottish-summary")
        self.assertEqual(code,200)
        result=json.loads(data)
        self.assertEqual(result["cohorts"]["2024"]["descriptive"]["full"]["one_bid_share"]["percent"],"23.73")
        self.assertNotIn(b'"labelled_processes"',data)
        for path in ("/api/scottish-summary?x=1","/api/scottish-summary/"):
            self.assertEqual(self.request(path)[0],404)
        self.assertEqual(self.request("/api/scottish-summary",extra={"Origin":"https://example.invalid"})[0],403)
        with patch("procurement.server.SCOTTISH_SHA256","0"*64):
            self.assertEqual(self.request("/api/scottish-summary")[0],503)

if __name__=="__main__":unittest.main()
