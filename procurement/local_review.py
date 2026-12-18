"""Local minimal evidence ledger. No raw payloads, names, addresses or contact fields in exports."""
import argparse,json,hashlib,os
from pathlib import Path
from collections import defaultdict
from .core import analyse,release_inventory,party_key
from .source import decode_package

MAX_FILE=16*1024*1024
MAX_TOTAL=128*1024*1024
def read_packages(paths):
    if not 1<=len(paths)<=100:raise ValueError("Invalid package count")
    total=0;packages=[];manifest=[];seen=set()
    for p in paths:
        if not p.is_file():raise ValueError("Expected regular local package file")
        with p.open("rb") as f:raw=f.read(MAX_FILE+1)
        total+=len(raw)
        if len(raw)>MAX_FILE or total>MAX_TOTAL:raise ValueError("Input exceeds budget")
        digest=hashlib.sha256(raw).hexdigest()
        if digest in seen:raise ValueError("Repeated package bytes")
        seen.add(digest)
        doc=decode_package(raw)
        packages.append(doc);manifest.append({"sha256":digest,"bytes":len(raw)})
    return packages,manifest

def build_ledger(packages,cutoff):
    accepted,inventory=release_inventory(packages,cutoff)
    base=analyse(packages,cutoff)
    by_release={(r["ocid"],r["id"]):r for _,r,_ in accepted}
    histories=defaultdict(list)
    for _,r,digest in accepted:
        # retain only technical release evidence; exclude arbitrary descriptive strings
        tags=r.get("tag",[])
        known={"planning","planningUpdate","tender","tenderUpdate","tenderAmendment","tenderCancellation","award","awardUpdate","awardCancellation","contract","contractUpdate","contractAmendment","implementation","implementationUpdate","contractTermination","compiled"}
        histories[r["ocid"]].append({"release_id":r["id"],"date":r["date"],"sha256":digest,"tags":[t for t in tags if isinstance(t,str) and t in known] if isinstance(tags,list) else []})
    observations=[]
    for x in base.pop("observations"):
        r=by_release[(x["ocid"],x["release_id"])]
        a=next(a for a in r["awards"] if a["id"]==x["award_id"])
        s=a.get("suppliers")
        reasons=[]
        if not x["supplier_allocated"]:
            reasons.append("multiple_supplier_entries" if isinstance(s,list) and len(s)>1 else "single_supplier_identifier_unresolved" if isinstance(s,list) and len(s)==1 else "missing_or_empty_supplier_list")
        if party_key(r.get("buyer"),r) is None:reasons.append("buyer_identifier_unresolved")
        observations.append({**x,"review_reasons":reasons,"observed_release_count":len(histories[x["ocid"]])})
    return {"schema":1,"cutoff":cutoff,"baseline":base,"observations":observations,"histories":dict(histories),"scope":"Local observed-release evidence only; not complete record reconstruction, compliance or misconduct. Technical identifiers may themselves be sensitive; keep this file local."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--as-of",required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("packages",nargs="+",type=Path);a=p.parse_args()
    root=Path("runs").resolve()
    target=a.output.resolve()
    if root not in target.parents: p.error("Output must be inside ignored runs directory")
    packs,manifest=read_packages(a.packages);doc=build_ledger(packs,a.as_of);doc["input_manifest"]=manifest
    target.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(doc,f,indent=2,allow_nan=False)
    print(json.dumps({"included_awards":len(doc["observations"]),"observed_processes":len(doc["histories"]),"output_written":True}))
if __name__=="__main__":main()
