"""Explicitly local, read-only evidence reviewer. Never hosts raw source packages."""
import argparse,hashlib,json,re
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
from http.server import BaseHTTPRequestHandler
from .http_boundary import LocalServer,allowed_request
from .core import identifier,instant,money
from .server import STATIC
from .source import unique_pairs,invalid_constant

MAX_LEDGER=32*1024*1024
MAX_AWARDS=10000
MAX_RELEASES=20000
REASONS={"multiple_supplier_entries","single_supplier_identifier_unresolved","missing_or_empty_supplier_list","buyer_identifier_unresolved"}
TAGS={"planning","planningUpdate","tender","tenderUpdate","tenderAmendment","tenderCancellation","award","awardUpdate","awardCancellation","contract","contractUpdate","contractAmendment","implementation","implementationUpdate","contractTermination","compiled"}

def technical(v):
    if not identifier(v) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,512}",v):raise ValueError("Unsafe technical identifier")
    return v

def digest(v):
    if not isinstance(v,str) or not re.fullmatch("[a-f0-9]{64}",v):raise ValueError("Invalid fingerprint")
    return v

def project(doc):
    """Strict projection; extra fields are never sent to the browser."""
    if not isinstance(doc,dict) or doc.get("schema")!=1:raise ValueError("Unknown ledger schema")
    kind=doc.get("evidence_kind","local_unverified")
    if kind not in ("local_unverified","fictional_fixture"):raise ValueError("Unknown evidence kind")
    cutoff=instant(doc["cutoff"])
    histories=doc["histories"];observations=doc["observations"]
    if not isinstance(histories,dict) or not isinstance(observations,list) or len(observations)>MAX_AWARDS or len(histories)>MAX_RELEASES:raise ValueError("Ledger exceeds limits")
    projected={};index={};n=0
    for key,rows in histories.items():
        ocid=technical(key)
        if not isinstance(rows,list) or not rows:raise ValueError("Invalid history")
        n+=len(rows)
        if n>MAX_RELEASES:raise ValueError("Too many releases")
        clean=[]
        last=None
        for x in rows:
            if not isinstance(x,dict):raise ValueError("Invalid release")
            rid=technical(x["release_id"]);d=instant(x["date"]);h=digest(x["sha256"])
            if d>cutoff or (last is not None and d<last) or (ocid,rid) in index:raise ValueError("Invalid history chronology or duplicate")
            tags=x["tags"]
            if not isinstance(tags,list) or not all(isinstance(t,str) and t in TAGS for t in tags):raise ValueError("Invalid release tags")
            r={"release_id":rid,"date":d.isoformat(),"sha256":h,"tags":tags}
            clean.append(r);index[(ocid,rid)]=r;last=d
        projected[ocid]=clean
    awards=[];seen=set();totals=defaultdict(Decimal);allocated_totals=defaultdict(Decimal)
    for x in observations:
        if not isinstance(x,dict):raise ValueError("Invalid observation")
        ocid,aid,rid=map(technical,(x["ocid"],x["award_id"],x["release_id"]))
        if (ocid,aid) in seen:raise ValueError("Duplicate award")
        seen.add((ocid,aid))
        r=index.get((ocid,rid));d=instant(x["release_date"]);h=digest(x["release_sha256"])
        if r is None or r["sha256"]!=h or r["date"]!=d.isoformat():raise ValueError("Missing award provenance")
        v=money(x["amount"]);c=x["currency"]
        if v is None or not isinstance(c,str) or not re.fullmatch("[A-Z]{3}",c):raise ValueError("Invalid value")
        flags=x["review_reasons"];allocated=x["supplier_allocated"]
        if type(allocated) is not bool or not isinstance(flags,list) or not all(isinstance(y,str) and y in REASONS for y in flags) or len(flags)!=len(set(flags)):raise ValueError("Invalid review reason")
        if allocated==bool(set(flags)-{"buyer_identifier_unresolved"}):raise ValueError("Inconsistent supplier resolution")
        if x["observed_release_count"]!=len(projected[ocid]):raise ValueError("Invalid history count")
        awards.append({"ocid":ocid,"award_id":aid,"release_id":rid,"release_date":d.isoformat(),"release_sha256":h,"amount":str(v),"currency":c,"supplier_allocated":allocated,"review_reasons":flags})
        totals[c]+=v
        if allocated:allocated_totals[c]+=v
    base=doc["baseline"]
    if base["included_awards"]!=len(awards) or set(totals)!=set(base["currency_summary"]):raise ValueError("Award reconciliation failure")
    for c,v in totals.items():
        if Decimal(base["currency_summary"][c]["observed_award_value"])!=v:raise ValueError("Financial reconciliation failure")
        if Decimal(base["currency_summary"][c]["allocated_single_supplier_value"])!=allocated_totals[c]:raise ValueError("Allocated value reconciliation failure")
    return {"evidence_kind":kind,"cutoff":cutoff.isoformat(),"observations":awards,"histories":projected,"summary":{"included_awards":len(awards),"observed_processes":len(projected),"release_count":n,"currency_totals":{c:str(v) for c,v in totals.items()}}}

def load(path):
    root=Path("runs").resolve();p=path.resolve()
    if root not in p.parents:raise ValueError("Ledger must be inside ignored runs directory")
    if not p.is_file():raise ValueError("Ledger must be a regular file")
    with p.open("rb") as f:raw=f.read(MAX_LEDGER+1)
    if len(raw)>MAX_LEDGER:raise ValueError("Ledger exceeds byte limit")
    doc=project(json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=invalid_constant));doc["ledger_sha256"]=hashlib.sha256(raw).hexdigest()
    return json.dumps(doc,separators=(",",":"),allow_nan=False).encode()

def make_review_server(path,port=8001):
    data=load(path)
    files={"/":("review.html","text/html; charset=utf-8"),"/app.css":("app.css","text/css; charset=utf-8"),"/review.css":("review.css","text/css; charset=utf-8"),"/review.js":("review.js","text/javascript; charset=utf-8")}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if not allowed_request(self):
                self.send_error(403);return
            if self.path=="/api/ledger":body,kind=data,"application/json"
            elif self.path in files:
                name,kind=files[self.path];body=(STATIC/name).read_bytes()
            else:self.send_error(404);return
            self.send_response(200)
            self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(body)))
            self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer");self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.end_headers();self.wfile.write(body)
        def log_message(self,*args):pass
    return LocalServer(("127.0.0.1",port),Handler)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("ledger",type=Path);a=p.parse_args()
    try:s=make_review_server(a.ledger)
    except (ValueError,KeyError,TypeError,OSError):p.error("Ledger validation failed. Check schema, input location and provenance.")
    print("Local evidence reviewer: http://127.0.0.1:8001",flush=True)
    with s:s.serve_forever()
if __name__=="__main__":main()
