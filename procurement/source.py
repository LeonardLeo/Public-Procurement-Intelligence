"""Bounded official-source probe. Never follow attachments or another host."""
from datetime import date
from urllib.parse import urlencode,urlsplit,urljoin
from urllib.request import Request,build_opener,HTTPRedirectHandler
from pathlib import Path
import hashlib,json,time,math
from collections import Counter

BASE="https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search"
MAX_BYTES=16*1024*1024
MAX_TOTAL=128*1024*1024
MIN_REQUEST_INTERVAL=10 # Conservative local policy, not a published provider quota.

def unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("Duplicate JSON key")
        out[k]=v
    return out

def invalid_constant(value):
    raise ValueError("Non-finite JSON constant")

def finite_float(value):
    result=float(value)
    if not math.isfinite(result):raise ValueError("Non-finite JSON number")
    return result

def strict_json(data):
    try:
        value=json.loads(data,object_pairs_hook=unique_pairs,parse_constant=invalid_constant,parse_float=finite_float)
    except RecursionError as exc:raise ValueError("JSON nesting limit") from exc
    pending=[(value,0)]
    while pending:
        node,depth=pending.pop()
        if depth>64:raise ValueError("JSON nesting limit")
        if isinstance(node,dict):pending.extend((x,depth+1) for x in node.values())
        elif isinstance(node,list):pending.extend((x,depth+1) for x in node)
    return value

def decode_package(data):
    package=strict_json(data)
    if not isinstance(package,dict) or not isinstance(package.get("releases"),list):raise ValueError("Unexpected OCDS response schema")
    return package

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ValueError("Unexpected source redirect")

def checked_url(link,current=BASE):
    if not isinstance(link,str) or len(link)>8192 or any(ord(c)<32 for c in link):raise ValueError("Invalid continuation")
    url=urljoin(current,link)
    a,b=urlsplit(url),urlsplit(BASE)
    if a.scheme!="https" or a.netloc!=b.netloc or a.path!=b.path or a.fragment:raise ValueError("Continuation outside approved endpoint")
    return url

def request_page(url):
    checked_url(url)
    with build_opener(NoRedirect()).open(Request(url,headers={"Accept":"application/json","User-Agent":"PublicProcurementIntelligence/0.1 research"}),timeout=30) as resp:
        if resp.status!=200:raise ValueError("Unexpected source status")
        data=resp.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError("Response exceeds byte limit")
    package=decode_package(data)
    return package,data

def first_url(day,page=1):
    if date.fromisoformat(day).isoformat()!=day:raise ValueError("Use YYYY-MM-DD")
    if type(page) is not int or not 1<=page<=100:raise ValueError("Invalid page")
    return BASE+"?"+urlencode({"publishedFrom":day+"T00:00:00Z","publishedTo":day+"T23:59:59Z","orderBy":"PublishedDate","order":"ASC","size":100,"page":page})

def fetch_page(day,page=1):
    url=first_url(day,page);package,raw=request_page(url)
    return package,{"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"page":page,"release_count":len(package["releases"]),"scope":"One page only; not complete source coverage."}

def acquire(day,max_pages=12,fetch=None,sink=None,pause=time.sleep):
    live=fetch is None
    if live:fetch=request_page
    if type(max_pages) is not int or not 1<=max_pages<=12:raise ValueError("Page cap outside range")
    url=first_url(day);visited=set();packages=[];pages=[];total=0;reason="page_cap"
    for i in range(max_pages):
        if url in visited:raise ValueError("Repeated continuation URL")
        visited.add(url)
        if live and i:pause(MIN_REQUEST_INTERVAL)
        package,raw=fetch(url)
        total+=len(raw)
        if len(raw)>MAX_BYTES or total>MAX_TOTAL:raise ValueError("Byte budget exceeded")
        digest=hashlib.sha256(raw).hexdigest()
        if any(p["sha256"]==digest for p in pages):raise ValueError("Repeated response bytes")
        if sink:sink(i+1,raw)
        packages.append(package)
        links=package.get("links")
        if links is not None and not isinstance(links,dict):raise ValueError("Invalid links object")
        pages.append({"page":i+1,"sha256":digest,"bytes":len(raw),"release_count":len(package["releases"]),"package_keys":sorted(package),"has_links_object":isinstance(links,dict)})
        nxt=links.get("next") if links is not None else None
        if nxt is not None and (not isinstance(nxt,str) or not nxt.strip()):raise ValueError("Invalid next link")
        if nxt is None:
            reason="no_next_in_links" if links is not None else "links_absent_unverified"
            break
        url=checked_url(nxt,url)
    return packages,{"source":BASE,"requested_day":day,"pages":pages,"total_bytes":total,"stop_reason":reason,"scope":"Observed search response sequence only. No population completeness or historical publication-time guarantee."}

def schema_inventory(packages):
    tags=Counter();status=Counter();currency=Counter();fields=Counter();counts=Counter()
    for p in packages:
        for r in p["releases"]:
            counts["releases"]+=1
            if not isinstance(r,dict):counts["malformed"]+=1;continue
            for k in ("buyer","tender","awards","contracts","parties","date","ocid","id"):
                if k in r:fields[k]+=1
            if isinstance(r.get("tag"),list):
                for t in r["tag"]:
                    if t in ("planning","planningUpdate","tender","tenderUpdate","tenderAmendment","tenderCancellation","award","awardUpdate","awardCancellation","contract","contractUpdate","contractAmendment","implementation","implementationUpdate","contractTermination","compiled"):tags[t]+=1
                    else:tags["other"]+=1
            for a in r.get("awards",[]) if isinstance(r.get("awards"),list) else []:
                counts["award_objects"]+=1
                if not isinstance(a,dict):continue
                s=a.get("status");status[s if s in ("pending","active","cancelled","unsuccessful") else "missing_or_other"]+=1
                v=a.get("value");c=v.get("currency") if isinstance(v,dict) else None
                currency[c if isinstance(c,str) and len(c)==3 and c.isascii() and c.isupper() else "missing_or_other"]+=1
    return {"counts":dict(counts),"release_field_presence":dict(fields),"tags":dict(tags),"award_statuses":dict(status),"award_currencies":dict(currency)}

def main():
    import argparse
    from .core import analyse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("day");p.add_argument("--max-pages",type=int,default=12);p.add_argument("--confirm-source-terms",action="store_true",required=True);p.add_argument("--aggregate-only",action="store_true")
    a=p.parse_args()
    first_url(a.day) # Validate before creating any path.
    sink=None
    if not a.aggregate_only:
        dest=Path("runs")/a.day;dest.mkdir(parents=True,exist_ok=False)
        def sink(i,raw):
            with (dest/f"page-{i:02}.json").open("xb") as out:out.write(raw)
    packages,meta=acquire(a.day,a.max_pages,sink=sink)
    result=analyse(packages,a.day+"T23:59:59Z");result.pop("observations")
    report={"acquisition":meta,"schema_inventory":schema_inventory(packages),"analysis":result}
    if not a.aggregate_only:
        (dest/"manifest.json").write_text(json.dumps(meta,indent=2))
    print(json.dumps(report,indent=2,allow_nan=False))
if __name__=="__main__":main()
