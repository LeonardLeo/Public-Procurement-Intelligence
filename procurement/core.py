"""Conservative latest explicit award observations; not a full OCDS compiler."""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json

def instant(value):
    if not isinstance(value,str): raise ValueError("Expected timestamp string")
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("A timezone is required")
    return t.astimezone(timezone.utc)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)

def identifier(value):
    return value if isinstance(value,str) and value.strip() and len(value)<=512 else None

def money(value):
    try:
        if isinstance(value,bool) or value is None:return None
        d=Decimal(str(value))
        return d if d.is_finite() and 0<=d<=Decimal("1e18") else None
    except (InvalidOperation,ValueError):return None

def release_inventory(packages,as_of):
    cutoff=instant(as_of)
    unique,conflicts={},set()
    counts=defaultdict(int)
    for package in packages:
        releases=package.get("releases") if isinstance(package,dict) else None
        if not isinstance(releases,list):raise ValueError("Expected OCDS release package")
        for release in releases:
            counts["input_releases"]+=1
            try:
                if not isinstance(release,dict):raise ValueError("Invalid release")
                ocid,rid=identifier(release.get("ocid")),identifier(release.get("id"))
                if not ocid or not rid:raise ValueError("Missing release key")
                date=instant(release["date"])
                if date>cutoff:
                    counts["after_cutoff"]+=1
                    continue
                digest=hashlib.sha256(canonical(release).encode()).hexdigest()
            except (KeyError,ValueError,TypeError,AttributeError,OverflowError):
                counts["invalid_release"]+=1
                continue
            key=(ocid,rid)
            if key in unique:
                if unique[key][2]==digest:counts["exact_duplicate"]+=1
                else:conflicts.add(key)
                continue
            unique[key]=(date,release,digest)
    counts["conflicting_release_keys"]=len(conflicts)
    quarantined={k[0] for k in conflicts}
    counts["quarantined_processes"]=len(quarantined)
    counts["accepted_releases"]=sum(k[0] not in quarantined for k in unique)
    return sorted((v for k,v in unique.items() if k[0] not in quarantined),key=lambda x:(x[0],x[1]["ocid"],x[1]["id"])),dict(counts)

def party_key(supplier,release):
    if not isinstance(supplier,dict):return None
    sid=identifier(supplier.get("id"))
    embedded=supplier.get("identifier")
    candidates=[embedded] if isinstance(embedded,dict) else []
    parties=release.get("parties",[])
    if sid and isinstance(parties,list):
        candidates += [p.get("identifier") for p in parties if isinstance(p,dict) and p.get("id")==sid and isinstance(p.get("identifier"),dict)]
    keys={(i["scheme"],i["id"]) for i in candidates if identifier(i.get("scheme")) and identifier(i.get("id"))}
    return next(iter(keys)) if len(keys)==1 else None

def analyse(packages,as_of):
    releases,counts=release_inventory(packages,as_of)
    latest,seen,ambiguous={},set(),set()
    malformed_processes=set()
    for date,r,digest in releases:
        awards=r.get("awards",[])
        if not isinstance(awards,list):
            counts["malformed_award_lists"]=counts.get("malformed_award_lists",0)+1
            malformed_processes.add(r["ocid"])
            continue
        local=set()
        for award in awards:
            aid=identifier(award.get("id")) if isinstance(award,dict) else None
            if not aid:
                counts["missing_award_id"]=counts.get("missing_award_id",0)+1
                malformed_processes.add(r["ocid"])
                continue
            key=(r["ocid"],aid)
            if key in local:
                ambiguous.add(key)
                continue
            local.add(key);seen.add(key)
            if key in latest and latest[key][0]==date:ambiguous.add(key)
            latest[key]=(date,r,award,digest)
    totals=defaultdict(Decimal);supplier_totals=defaultdict(Decimal);flags=defaultdict(int);observations=[]
    for key,(_,r,a,digest) in sorted(latest.items()):
        if key[0] in malformed_processes:
            flags["malformed_process_award"]+=1
            continue
        if key in ambiguous:
            flags["ambiguous_award_history"]+=1
            continue
        status=a.get("status");value=a.get("value")
        amount=money(value.get("amount")) if isinstance(value,dict) else None
        currency=value.get("currency") if isinstance(value,dict) else None
        if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isupper() or not currency.isalpha():currency=None
        if status!="active":
            flags["non_active_or_unknown_status"]+=1;continue
        if amount is None or currency is None:
            flags["missing_or_invalid_value"]+=1;continue
        totals[currency]+=amount
        suppliers=a.get("suppliers")
        ids=[party_key(s,r) for s in suppliers] if isinstance(suppliers,list) else []
        resolved=len(ids)==1 and ids[0] is not None
        if resolved:supplier_totals[(currency,*ids[0])]+=amount
        else:flags["unallocated_supplier_award"]+=1
        observations.append({"ocid":key[0],"award_id":key[1],"release_id":r["id"],"release_date":r["date"],"release_sha256":digest,"amount":str(amount),"currency":currency,"supplier_allocated":resolved})
    concentration={}
    for c,total in sorted(totals.items()):
        amounts=[v for (cur,_,_),v in supplier_totals.items() if cur==c]
        allocated=sum(amounts,Decimal(0))
        concentration[c]={"observed_award_value":str(total),"allocated_single_supplier_value":str(allocated),"allocation_coverage":float(allocated/total) if total else None,"supplier_count":len(amounts),"hhi_allocated_subset":float(sum((v/allocated)**2 for v in amounts)) if allocated else None}
    return {"as_of":as_of,"inventory":counts,"distinct_award_keys_seen":len(seen),"included_awards":len(observations),"quality_flags":dict(flags),"currency_summary":concentration,"observations":observations,"scope":"Latest explicit active award observations, not actual spending, legal compliance or corruption findings. Concentration applies only to allocated single-supplier subset. No currency conversion or fuzzy identity merging."}
