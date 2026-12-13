"""One-shot independent Scottish publication format pilot; aggregate output only.

No Contracts Finder access, attachments, follow-up record harvesting, retries,
redirects or raw persistence. Never triggered by ordinary verification.
"""
import argparse,hashlib,json,time
from pathlib import Path
from collections import Counter
from urllib.request import Request,build_opener
from urllib.error import HTTPError,URLError
from procurement.source import NoRedirect,strict_json,MAX_BYTES
from procurement.core import release_inventory,identifier,instant
from procurement.research import preflight

PLAN=(
    ("documented_family","https://api.publiccontractsscotland.gov.uk/v1/Notice?id=ocds-r6ebe6-0000517932"),
    ("documented_month","https://api.publiccontractsscotland.gov.uk/v1/Notices?dateFrom=04-2019&noticeType=2&outputType=0"),
)
CUTOFF="2026-12-13T00:00:00Z"
SPLIT="2020-01-01T00:00:00Z"
ATTRIBUTION="Contains public sector information licensed under the Open Government Licence v3.0, where applicable."
KNOWN_TAGS=frozenset(("planning","planningUpdate","tender","tenderUpdate","tenderAmendment","tenderCancellation","award","awardUpdate","awardCancellation","contract","contractUpdate","contractAmendment","implementation","implementationUpdate","contractTermination","compiled"))

def fetch(url):
    if url not in {v for _,v in PLAN}:raise ValueError("Outside pilot plan")
    request=Request(url,headers={"Accept":"application/json","User-Agent":"PublicProcurementIntelligence/0.1 research"})
    with build_opener(NoRedirect()).open(request,timeout=25) as response:
        if response.status!=200:raise ValueError("Unexpected status")
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Response budget exceeded")
    return raw

def shape(doc):
    if not isinstance(doc,dict):raise ValueError("Unknown response envelope")
    if ("records" in doc)==("releases" in doc):raise ValueError("Unknown response envelope")
    if "records" in doc:
        if not isinstance(doc["records"],list):raise ValueError("Invalid record package")
        rows=[];references=Counter();seen=set()
        for record in doc["records"]:
            if not isinstance(record,dict) or not identifier(record.get("ocid")):raise ValueError("Invalid record")
            key=record["ocid"]
            if key in seen:raise ValueError("Repeated history")
            seen.add(key)
            history=record.get("releases")
            if not isinstance(history,list) or not history:raise ValueError("Missing embedded releases")
            if any(not isinstance(r,dict) or r.get("ocid")!=key or "url" in r for r in history):raise ValueError("Linked or mismatched release")
            rows.extend(history)
            for field in ("compiledRelease","versionedRelease"):
                if isinstance(record.get(field),dict):references[field]+=1
        return rows,"record_package",dict(references)
    if not isinstance(doc["releases"],list):raise ValueError("Invalid release package")
    return doc["releases"],"release_package",{}

def inspect(raw):
    doc=strict_json(raw)
    rows,kind,refs=shape(doc)
    if not rows:raise ValueError("Empty response")
    if len(rows)>10000:raise ValueError("Release count budget exceeded")
    accepted,inventory=release_inventory([{"releases":rows}],CUTOFF)
    tags=Counter();fields=Counter();history=Counter()
    for _,r,_ in accepted:
        history[r["ocid"]]+=1
        for tag in r.get("tag",[]) if isinstance(r.get("tag"),list) else []:
            tags[tag if isinstance(tag,str) and tag in KNOWN_TAGS else "other"]+=1
        for key in ("tender","awards","contracts","buyer","parties"):
            if isinstance(r.get(key),(dict,list)):fields[key]+=1
    report={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"kind":kind,
            "declared_version":doc.get("version") if doc.get("version") in ("1.0","1.1") else "other_or_missing",
            "declared_extension_count":len(doc["extensions"]) if isinstance(doc.get("extensions"),list) else 0,
            "reference_counts":refs,"inventory":inventory,"tags":dict(tags),"structured_field_presence":dict(fields),
            "processes":len(history),"processes_with_multiple_releases":sum(n>1 for n in history.values())}
    try:eligible,_=preflight([{"releases":rows}],CUTOFF,SPLIT)
    except ValueError:report["preflight_status"]="rejected"
    else:report["preflight"]=eligible
    return report

def run(get=fetch,pause=time.sleep):
    report={"kind":"separate_scottish_format_pilot","source":"Public Contracts Scotland","attribution":ATTRIBUTION,
            "planned_requests":len(PLAN),"attempts":[],"scope":"Documentation examples only. Not representative, not pooled with Contracts Finder. No original records retained or model fitted."}
    for index,(label,url) in enumerate(PLAN):
        if index:pause(10)
        item={"sample":label};report["attempts"].append(item)
        try:
            raw=get(url)
            item.update(inspect(raw));item["status"]="observed"
        except HTTPError as exc:
            item.update(status="http_stop",http_status=exc.code);break
        except (URLError,TimeoutError,OSError):
            item["status"]="network_stop";break
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
            item["status"]="format_or_budget_stop";break
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-scottish-source-terms",action="store_true",required=True);p.parse_args()
    report=run()
    folder=Path("runs");folder.mkdir(exist_ok=True)
    (folder/"scotland-pilot.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    print("Scottish pilot:",json.dumps(report,allow_nan=False))
    if any(x["status"]!="observed" for x in report["attempts"]):raise SystemExit("Pilot stopped; do not retry automatically")
if __name__=="__main__":main()
