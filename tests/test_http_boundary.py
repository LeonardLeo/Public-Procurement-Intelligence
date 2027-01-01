import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from procurement.server import make_server
from procurement.review_server import make_review_server
from procurement.local_review import build_ledger
from procurement.competition_demo import fixture,CUTOFF

class LocalBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path("runs")
        root.mkdir(exist_ok=True)
        cls.temp=tempfile.TemporaryDirectory(dir=root)
        path=Path(cls.temp.name)/"ledger.json"
        path.write_text(json.dumps(build_ledger(fixture(),CUTOFF)))
        cls.servers=[make_server(0),make_review_server(path,0)]
        cls.threads=[]
        for server in cls.servers:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            cls.threads.append(thread)
    @classmethod
    def tearDownClass(cls):
        for server,thread in zip(cls.servers,cls.threads):
            server.shutdown();server.server_close();thread.join()
        cls.temp.cleanup()
    def request(self,server,path,headers=(),method="GET",host=True):
        c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
        try:
            c.putrequest(method,path,skip_host=True)
            if host:c.putheader("Host",f"127.0.0.1:{server.server_port}")
            for key,value in headers:c.putheader(key,value)
            c.endheaders()
            r=c.getresponse();return r.status,dict(r.getheaders()),r.read()
        finally:c.close()
    def test_origin_boundaries_both_servers(self):
        for server,path in zip(self.servers,("/api/initial","/api/ledger")):
            for headers in [(("Origin","https://unrelated.example"),),
                            (("Origin","null"),),
                            (("Origin","http://localhost:1"),),
                            (("Sec-Fetch-Site","same-site"),),
                            (("Sec-Fetch-Site","cross-site"),),
                            (("Sec-Fetch-Site","unexpected"),),
                            (("Sec-Fetch-Site","same-origin"),("Sec-Fetch-Site","none")),
                            (("Host",f"localhost:{server.server_port}"),)]:
                with self.subTest(path=path,headers=headers):
                    self.assertEqual(self.request(server,path,headers)[0],403)
            self.assertEqual(self.request(server,path,host=False)[0],403)
            origin=f"http://127.0.0.1:{server.server_port}"
            self.assertEqual(self.request(server,path,(("Origin",origin),("Sec-Fetch-Site","same-origin")))[0],200)
    def test_cross_view_routes_and_mutations(self):
        a,b=self.servers
        self.assertEqual(self.request(a,"/api/ledger")[0],404)
        self.assertEqual(self.request(b,"/api/initial")[0],404)
        for server,path in zip(self.servers,("/api/initial","/api/ledger")):
            for method in ("POST","PUT","DELETE","PATCH"):
                self.assertNotEqual(self.request(server,path,method=method)[0],200)
            self.assertEqual(self.request(server,path+"?x=1")[0],404)
            status,headers,_=self.request(server,path)
            self.assertEqual(status,200)
            self.assertEqual(headers["Cache-Control"],"no-store")
            self.assertEqual(headers["Cross-Origin-Resource-Policy"],"same-origin")
            self.assertNotIn("Access-Control-Allow-Origin",headers)

    def test_nonloopback_binding_refused(self):
        from procurement.http_boundary import LocalServer
        from procurement.server import Handler
        with self.assertRaisesRegex(ValueError,"loopback"):LocalServer(("0.0.0.0",0),Handler)
