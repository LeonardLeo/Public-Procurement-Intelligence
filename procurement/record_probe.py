"""Bounded source-specific record-history study. Output aggregates only."""
from collections import Counter,defaultdict
import hashlib,json,re,time,argparse
from urllib.parse import quote
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError
from .source import acquire,NoRedirect,MAX_BYTES,MIN_REQUEST_INTERVAL,unique_pairs,invalid_constant
from .core import instant,identifier,party_key

RECORD_ROOT="https://www.contractsfinder.service.gov.uk/Published/Notice/records/"
CATEGORIES=("awardUpdate","tenderAmendment","award","tender","planning")
CUTOFF="2024-06-03T23:59:59Z"

def selection(packages,per_category=4):
    if not 1<=per_category<=4:raise ValueError("Sample cap")
    groups=defaultdict(set);used=set();out=[]
    for p in packages:
        for r in p["releases"]:
            if not isinstance(r,dict):continue
            ocid=identifier(r.get("ocid"));tags=r.get("tag")
            if not ocid or not isinstance(tags,list):continue
            for tag in CATEGORIES:
                if tag in tags:groups[tag].add(ocid)
    for tag in CATEGORIES:
        ordered=sorted(groups[tag]-used,key=lambda v:(hashlib.sha256(v.encode()).hexdigest(),v))
        for ocid in ordered[:per_category]:
            used.add(ocid);out.append((tag,ocid))
    return out

def record_url(ocid):
    if not isinstance(ocid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",ocid):raise ValueError("Invalid process identifier")
    return RECORD_ROOT+quote(ocid,safe="")+".json"

def fetch_record(ocid):
    with build_opener(NoRedirect()).open(Request(record_url(ocid),headers={"Accept":"application/json","User-Agent":"PublicProcurementIntelligence/0.1 research"}),timeout=25) as r:
        if r.status!=200:raise ValueError("Unexpected response status")
        raw=r.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Record exceeds limit")
    return json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=invalid_constant),len(raw)

def record_releases(doc,ocid):
    if not isinstance(doc,dict):raise ValueError("Unexpected record shape")
    if isinstance(doc.get("records"),list):
        records=doc["records"]
        if len(records)!=1 or not isinstance(records[0],dict):raise ValueError("Unexpected record inventory")
        rec=records[0]
    else:rec=doc
    if rec.get("ocid")!=ocid:raise ValueError("Record identifier mismatch")
    releases=rec.get("releases")
    if not isinstance(releases,list) or not releases or any(not isinstance(x,dict) or x.get("ocid")!=ocid for x in releases):raise ValueError("Missing or mismatched release history")
    return releases

def inspect_history(releases,cutoff=CUTOFF):
    cutoff=instant(cutoff);counts=Counter();versions=defaultdict(list)
    for r in releases:
        counts["history_releases"]+=1
        try:t=instant(r.get("date"))
        except (ValueError,TypeError):counts["invalid_dates"]+=1;continue
        if t>cutoff:counts["future_releases"]+=1;continue
        counts["as_of_releases"]+=1
        awards=r.get("awards")
        if not isinstance(awards,list):continue
        for a in awards:
            if not isinstance(a,dict) or not identifier(a.get("id")):counts["invalid_award_keys"]+=1;continue
            counts["award_versions"]+=1;versions[a["id"]].append((t,a))
            for key in ("status","value","suppliers","date"):
                if key not in a:counts["missing_"+key]+=1
                elif a[key] is None:counts["null_"+key]+=1
            s=a.get("suppliers")
            if isinstance(s,list):
                if len(s)>1:counts["joint_versions"]+=1
                if len(s)==1 and party_key(s[0],r) is not None:counts["resolved_single_versions"]+=1
                elif len(s)==1:counts["unresolved_single_versions"]+=1
                elif not s:counts["empty_supplier_versions"]+=1
            else:counts["absent_or_invalid_suppliers"]+=1
    counts["distinct_award_keys"]=len(versions)
    for history in versions.values():
        if len(history)>1:counts["repeated_award_keys"]+=1
        history.sort(key=lambda x:x[0])
        for (t,old),(u,new) in zip(history,history[1:]):
            if t==u:counts["same_time_award_versions"]+=1;continue
            for key in ("status","value","suppliers","date"):
                if key in old and key not in new:counts["previously_present_then_omitted_"+key]+=1
                elif key in old and key in new and old[key]!=new[key]:counts["changed_"+key]+=1
    return counts

def run(packages,meta,fetch=fetch_record,pause=time.sleep):
    groups={tag:Counter() for tag in CATEGORIES};total=0
    stop="sample_exhausted"
    for tag,ocid in selection(packages):
        pause(MIN_REQUEST_INTERVAL)
        stats=groups[tag];stats["requested_records"]+=1
        try:
            doc,n=fetch(ocid);total+=n
            if total>128*1024*1024:raise RuntimeError("Record total budget exceeded")
            releases=record_releases(doc,ocid)
            stats.update(inspect_history(releases));stats["successful_records"]+=1
        except HTTPError as e:
            stats["http_"+str(e.code)]+=1
            if e.code in (403,429,503):
                stop="http_"+str(e.code);break
        except (URLError,TimeoutError):
            stats["network_error"]+=1;stop="network_error";break
        except (ValueError,TypeError,KeyError,UnicodeError):stats["invalid_record"]+=1
    result={"stop_reason":stop,"cohort_acquisition":meta,"sample_rule":"up to four distinct processes per category, SHA-256 ordering, no replacement","record_response_bytes":total,"groups":{k:dict(v) for k,v in groups.items()},"scope":"Record histories as returned now; sample not representative. Only releases dated by cutoff enter award version counts. No complete merged record, misconduct or coverage claim."}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-source-terms",action="store_true",required=True);p.parse_args()
    packages,meta=acquire("2024-06-03")
    result=run(packages,meta)
    print(json.dumps(result,indent=2,allow_nan=False))
    if result["stop_reason"]!="sample_exhausted" or not sum(g.get("successful_records",0) for g in result["groups"].values()):raise SystemExit("Record study incomplete")
if __name__=="__main__":main()
