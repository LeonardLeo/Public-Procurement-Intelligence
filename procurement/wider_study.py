"""Predeclared systematic historical sample with durable aggregate checkpoints."""
import argparse
import hashlib
import json
import os
import tempfile
import time
from datetime import date,timedelta
from pathlib import Path
from urllib.error import HTTPError,URLError
from .source import acquire,schema_inventory,MIN_REQUEST_INTERVAL
from .network import analyse_network
from .cohort_study import metadata
from .sector import study
DAYS=tuple((date(2024,m,1)+timedelta(days=(-date(2024,m,1).weekday())%7)).isoformat() for m in range(1,13))
PROTOCOL="systematic-first-mondays-2024-v2"
MAX_CHECKPOINT_BYTES=16*1024*1024
SCOPE="First Mondays, separate daily cohorts, not representative or exhaustive. No additive spending total or raw records."

def digest(report):
    payload={k:v for k,v in report.items() if k!="sha256"}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("Duplicate checkpoint key")
        out[k]=v
    return out

def load(path):
    if not path.exists():
        return {"protocol":PROTOCOL,"planned_days":list(DAYS),"cohorts":[],"scope":SCOPE}
    with path.open("rb") as stream:
        raw=stream.read(MAX_CHECKPOINT_BYTES+1)
    if len(raw)>MAX_CHECKPOINT_BYTES:raise ValueError("Checkpoint exceeds size budget")
    report=json.loads(raw,object_pairs_hook=unique_pairs)
    if not isinstance(report,dict) or set(report)!={"protocol","planned_days","cohorts","scope","stop","sha256"}:
        raise ValueError("Checkpoint shape mismatch")
    if report["protocol"]!=PROTOCOL or report["planned_days"]!=list(DAYS) or report["scope"]!=SCOPE:
        raise ValueError("Checkpoint protocol mismatch")
    if report["sha256"]!=digest(report):raise ValueError("Checkpoint integrity mismatch")
    cohorts=report["cohorts"]
    if not isinstance(cohorts,list) or len(cohorts)>len(DAYS):
        raise ValueError("Checkpoint cohort count mismatch")
    for i,c in enumerate(cohorts):
        if not isinstance(c,dict) or set(c)!={"day","acquisition","metadata","schema","network","sector"} or c["day"]!=DAYS[i]:
            raise ValueError("Checkpoint chronology or cohort shape mismatch")
        if any(not isinstance(c[k],dict) for k in ("acquisition","metadata","schema","network","sector")):
            raise ValueError("Checkpoint cohort structure mismatch")
        if c["acquisition"].get("requested_day",c["day"])!=c["day"]:
            raise ValueError("Checkpoint acquisition date mismatch")
    stop=report["stop"]
    if not isinstance(stop,dict) or not isinstance(stop.get("reason"),str):
        raise ValueError("Checkpoint stop mismatch")
    if stop["reason"]=="all_planned_windows_retrieved" and len(cohorts)!=len(DAYS):
        raise ValueError("Incomplete checkpoint marked complete")
    if "day" in stop and (len(cohorts)==len(DAYS) or stop["day"]!=DAYS[len(cohorts)]):
        raise ValueError("Checkpoint stop date mismatch")
    return report

def save(path,report):
    report["sha256"]=digest(report)
    raw=json.dumps(report,indent=2,allow_nan=False).encode()
    if len(raw)>MAX_CHECKPOINT_BYTES:raise ValueError("Checkpoint exceeds size budget")
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=path.name+".",suffix=".tmp",delete=False) as stream:
            temp=Path(stream.name)
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        temp.replace(path)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)

def collect(path,fetch=acquire,pause=time.sleep,max_windows=1,resume_after_stop=False):
    if type(resume_after_stop) is not bool:raise ValueError("Resume permission must be boolean")
    if type(max_windows) is not int or not 1<=max_windows<=len(DAYS):
        raise ValueError("Window budget outside range")
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    lock=path.with_name(path.name+".lock")
    # Exclusive local lock. After a killed process, inspect before removing it.
    with lock.open("x") as handle:
        handle.write(str(os.getpid()))
    try:
        report=load(path)
        reason=report.get("stop",{}).get("reason")
        if reason and reason not in ("checkpoint","window_budget","all_planned_windows_retrieved") and not resume_after_stop:
            raise ValueError("Prior abnormal stop requires explicit reviewed resume")
        start=len(report["cohorts"])
        for day in DAYS[start:start+max_windows]:
            try:
                packs,manifest=fetch(day)
                cutoff=day+"T23:59:59Z"
                cohort={"day":day,"acquisition":manifest,"metadata":metadata(packs,day),"schema":schema_inventory(packs),"network":analyse_network(packs,cutoff),"sector":study(packs,cutoff)}
            except HTTPError as e:
                report["stop"]={"day":day,"reason":"http_"+str(e.code)}
                save(path,report);return report
            except (URLError,TimeoutError):
                report["stop"]={"day":day,"reason":"network_error"}
                save(path,report);return report
            except (ValueError,TypeError,KeyError,OverflowError,AssertionError):
                report["stop"]={"day":day,"reason":"validation_error"}
                save(path,report)
                raise
            report["cohorts"].append(cohort)
            report["stop"]={"reason":"checkpoint"};save(path,report)
            if len(report["cohorts"])<min(start+max_windows,len(DAYS)):pause(MIN_REQUEST_INTERVAL)
        report["stop"]={"reason":"all_planned_windows_retrieved" if len(report["cohorts"])==len(DAYS) else "window_budget"}
        save(path,report);return report
    finally:
        lock.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint",type=Path,default=Path("runs/wider-study.json"))
    p.add_argument("--max-windows",type=int,default=1)
    p.add_argument("--confirm-source-terms",action="store_true",required=True)
    p.add_argument("--resume-after-stop",action="store_true",help="Only after reviewing the cause, access restrictions and any provider wait guidance")
    a=p.parse_args()
    report=collect(a.checkpoint,max_windows=a.max_windows,resume_after_stop=a.resume_after_stop)
    print(json.dumps({"completed_windows":len(report["cohorts"]),"stop":report["stop"]},indent=2))
if __name__=="__main__":main()
