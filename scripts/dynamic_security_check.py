"""Bounded active checks against ephemeral loopback applications."""
import concurrent.futures,http.client,json,socket,tempfile,threading,time
from pathlib import Path
from procurement.server import make_server
from procurement.review_server import make_review_server
from procurement.local_review import build_ledger
from procurement.competition_demo import fixture,CUTOFF
def request(port,path,method="GET",headers=None):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=4)
    try:
        c.request(method,path,headers=headers or {})
        r=c.getresponse();return r.status,dict(r.getheaders()),r.read()
    finally:c.close()
def require(condition,message):
    if not condition:raise AssertionError(message)
def audit(server,valid,forbidden):
    port=server.server_port;checks=0
    def check(path,expected,method="GET",headers=None):
        nonlocal checks
        status,h,body=request(port,path,method,headers)
        require(status in expected,"Unexpected route/method/origin response")
        require(h.get("Cache-Control")=="no-store" and h.get("X-Content-Type-Options")=="nosniff" and "frame-ancestors 'none'" in h.get("Content-Security-Policy","") and h.get("Cross-Origin-Resource-Policy")=="same-origin","Missing response protection")
        require("Access-Control-Allow-Origin" not in h,"Unexpected CORS")
        require(b"PRIVATE_SENTINEL" not in body,"Unprojected input disclosure")
        checks+=1
    check(valid,{200})
    for path in (forbidden,"/runs/private.json","/../README.md","/%2e%2e/README.md","/docs/evidence/cohort-network.json",valid+"?raw=1",valid+"%00","//"+valid.lstrip("/"),"http://127.0.0.1:"+str(port)+valid):
        check(path,{400,404})
    for method in ("POST","PUT","DELETE","PATCH","OPTIONS","HEAD"):check(valid,{501},method)
    for headers in ({"Origin":"https://example.invalid"},{"Sec-Fetch-Site":"cross-site"},{"Host":"example.invalid"},{"Content-Length":"1"},{"Transfer-Encoding":"chunked"}):
        check(valid,{403},headers=headers)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results=list(ex.map(lambda _:request(port,valid)[0],range(32)))
    require(results==[200]*32,"Concurrent normal reads failed");checks+=32
    sockets=[]
    try:
        for _ in range(16):
            s=socket.create_connection(("127.0.0.1",port),timeout=3);sockets.append(s)
            s.sendall(b"GET / HTTP/1.1\r\n")
        for _ in range(100):
            if server._slots._value==0:break
            time.sleep(.02)
        require(server._slots._value==0,"Worker capacity not reached")
        try:
            status,_,_=request(port,valid)
            require(status!=200,"Request accepted above capacity")
        except (OSError,http.client.HTTPException):pass
        checks+=1
    finally:
        for s in sockets:s.close()
    for _ in range(100):
        if server._slots._value==16:break
        time.sleep(.02)
    require(server._slots._value==16,"Worker slots not returned")
    check(valid,{200})
    return {"checks":checks,"concurrent_reads":32,"saturated_workers":16,"recovered":True}
def main():
    root=Path("runs");root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        path=Path(folder)/"audit.json";doc=build_ledger(fixture(),CUTOFF)
        doc["private_note"]="PRIVATE_SENTINEL";path.write_text(json.dumps(doc))
        servers=[make_server(0),make_review_server(path,0)]
        threads=[threading.Thread(target=s.serve_forever,daemon=True) for s in servers]
        for t in threads:t.start()
        try:
            results=[audit(s,v,f) for s,v,f in zip(servers,("/api/initial","/api/ledger"),("/api/ledger","/api/initial"))]
            results.append(audit(servers[0],"/api/scottish-history","/api/ledger"))
            results.append(audit(servers[0],"/api/scottish-summary","/api/ledger"))
            
        finally:
            for s,t in zip(servers,threads):s.shutdown();s.server_close();t.join()
    report={"aggregate_viewer":results[0],"local_review":results[1],"scottish_aggregate":results[2],"scottish_summary":results[3],"scope":"Local synthetic inputs and bounded active checks only; not independent penetration testing."}
    (root/"dynamic-security.json").write_text(json.dumps(report,indent=2))
    print("Dynamic security:",json.dumps(report))
if __name__=="__main__":main()
