"""Bounded, repeatable synthetic workloads and local-read responsiveness.

The workload is fictional; wall times are environment-specific, not an SLA.
"""
import concurrent.futures
import http.client
import json
from pathlib import Path
from statistics import median
from threading import Thread
from time import perf_counter
import tracemalloc
from procurement.compiler import compile_packages,compile_process,version_process
from procurement.server import make_server

def require(ok,message):
    if not ok:raise RuntimeError(message)

def run():
    item={"type":"object","properties":{"id":{"type":"string"},"amount":{"type":"integer"}}}
    schema={"properties":{"ocid":{"type":"string"},"id":{"omitWhenMerged":True},
                          "date":{"omitWhenMerged":True},"tag":{"omitWhenMerged":True},
                          "awards":{"type":"array","items":item}}}
    histories=[[{"ocid":f"fiction-{p}","id":f"r-{n}","date":f"2024-01-{n+1:02}T00:00:00Z",
                 "tag":["award"],"awards":[{"id":f"a-{i}","amount":n+i} for i in range(10)]}
                for n in range(10)] for p in range(100)]
    cutoff="2024-01-31T00:00:00Z"
    packages=[{"version":"1.1","releases":[r for h in histories for r in h]}]
    tracemalloc.start();start=perf_counter()
    records=compile_packages(packages,schema,cutoff,versioned=True)
    seconds=perf_counter()-start;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    start=perf_counter()
    oracle={h[0]["ocid"]:(compile_process(h,schema,cutoff),version_process(h,schema,cutoff)) for h in histories}
    separate_seconds=perf_counter()-start
    require(len(records)==100,"Record count")
    for row in records:
        require((row["compiledRelease"],row["versionedRelease"])==oracle[row["ocid"]],"Combined compiler mismatch")
        require(row["compiledRelease"]["awards"][-1]["amount"]==18,"Independent final-value check")
        require(len(row["versionedRelease"]["awards"][-1]["amount"])==10,"Independent history check")
    require(seconds<30 and peak<128*1024*1024,"Synthetic compiler resource budget")
    server=make_server(0);thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    def request(i):
        path=("/api/scottish-summary","/api/cohorts")[i%2]
        start=perf_counter()
        c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
        try:
            c.request("GET",path);res=c.getresponse();body=res.read()
            require(res.status==200 and json.loads(body),"Response integrity")
            return perf_counter()-start
        finally:c.close()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:times=list(pool.map(request,range(64)))
    finally:server.shutdown();server.server_close();thread.join()
    times.sort()
    require(times[-1]<5,"Bounded HTTP read budget")
    result={"scope":"Synthetic compiler workload and loopback read timings; environment-specific, no production SLA",
            "compiler":{"processes":100,"releases":1000,"award_versions":10000,"records":len(records),
                        "elapsed_with_tracemalloc_seconds":round(seconds,4),"peak_traced_bytes":peak,
                        "separate_reference_calls_seconds_untraced":round(separate_seconds,4),
                        "combined_outputs_equal_separate_calls":True},
            "http":{"requests":64,"workers":8,"median_ms":round(median(times)*1000,2),
                    "p95_ms":round(times[60]*1000,2),"max_ms":round(times[-1]*1000,2)}}
    out=Path("runs");out.mkdir(exist_ok=True)
    (out/"performance.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":run()
