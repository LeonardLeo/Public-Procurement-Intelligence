"""Loopback-only, read-only aggregate evidence viewer."""
from .http_boundary import LocalServer,LocalHandler,allowed_request
from pathlib import Path
import json
import hashlib
from .competition_demo import report as competition_demo
from .lifecycle_demo import report as lifecycle_demo
from .scottish_summary import summarise
DEMOS={"/api/competition-demo":competition_demo,"/api/lifecycle-demo":lifecycle_demo}
ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/"procurement"/"web"
EVIDENCE=ROOT/"docs"/"evidence"
SCOTTISH_REPORT=ROOT/"docs"/"research"/"scottish-history-2024-2025.json"
SCOTTISH_SHA256="45b4b9e85d6827b814379953397eb68d3752f6eac5c2c4505373fdc99b7f2905"
FILES={"/api/scottish-summary":(SCOTTISH_REPORT,"application/json"),"/scottish":(STATIC/"scottish.html","text/html; charset=utf-8"),"/scottish.js":(STATIC/"scottish.js","text/javascript; charset=utf-8"),"/api/scottish-history":(SCOTTISH_REPORT,"application/json"),"/":(STATIC/"index.html","text/html; charset=utf-8"),"/app.css":(STATIC/"app.css","text/css; charset=utf-8"),"/app.js":(STATIC/"app.js","text/javascript; charset=utf-8"),"/competition.js":(STATIC/"competition.js","text/javascript; charset=utf-8"),"/lifecycle.js":(STATIC/"lifecycle.js","text/javascript; charset=utf-8"),
       "/api/initial":(EVIDENCE/"initial-source-probe.json","application/json"),"/api/history":(EVIDENCE/"record-history.json","application/json"),"/api/cohorts":(EVIDENCE/"cohort-network.json","application/json"),"/api/reference":(EVIDENCE/"reference-merge.json","application/json"),"/api/identity-recovered":(EVIDENCE/"identity-diagnostics-recovered.json","application/json")}
# Independent of the Git-blob pins in test_provenance. Verify the exact bytes
# we actually return, not a previous read of the file.
FROZEN_SHA256={
    "/api/initial":"f65883652601e98c2ab25fce91bdf8bb42e01eac1c6f1865b0de33cc8a4e798e",
    "/api/history":"42926b4efb2f4c100c650bab8c2a1fef5a901f1dc18c55cf7199b86423623aa2",
    "/api/cohorts":"771ddddbf4b18f2e909c899ee9e4f8d7474c99c4dc4c72f08aa0022add18345a",
    "/api/reference":"6d08a8cf68612e39dd29d335de84dd8553e58d29652f6f0bf1fd838455ff2c1f",
    "/api/identity-recovered":"3c3155fd3fdaa58c64f9912cdf94228191c43c09bdfc2173498a8ac3ee1fa1e7",
}
class Handler(LocalHandler):
    def do_GET(self):
        if not allowed_request(self):
            self.send_error(403);return
        if self.path not in FILES and self.path not in DEMOS:
            self.send_error(404);return
        try:
            if self.path in DEMOS:
                content_type="application/json"
                data=json.dumps(DEMOS[self.path](),allow_nan=False).encode()
            else:
                p,content_type=FILES[self.path]
                with p.open("rb") as src:data=src.read(4*1024*1024+1)
            if len(data)>4*1024*1024:raise ValueError()
            expected=SCOTTISH_SHA256 if self.path in ("/api/scottish-history","/api/scottish-summary") else FROZEN_SHA256.get(self.path)
            if expected and hashlib.sha256(data).hexdigest()!=expected:raise ValueError("Aggregate fingerprint changed")
            if self.path=="/api/scottish-summary":
                data=json.dumps(summarise(json.loads(data)),allow_nan=False).encode()
                if len(data)>4*1024*1024:raise ValueError("Derived summary exceeds budget")
        except (OSError,ValueError,KeyError,TypeError):self.send_error(503);return
        self.send_response(200)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)))
        self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
def make_server(port=8000):
    return LocalServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    with make_server() as s:
        print("Research workbench: http://127.0.0.1:8000",flush=True)
        s.serve_forever()
