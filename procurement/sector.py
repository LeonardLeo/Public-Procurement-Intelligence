"""Publication-cohort tender and competition diagnostics; no legal threshold judgments."""
from collections import Counter,defaultdict
from decimal import Decimal
from statistics import median
import re
from .core import analyse,release_inventory,instant,party_key

METHODS={"open","selective","limited","direct"}

def division(t):
    # Only one explicit tender CPV division; no arbitrary selection of first item.
    if not isinstance(t,dict):return "missing"
    items=t.get("items")
    if not isinstance(items,list) or not items:return "missing"
    out=set()
    for i in items:
        c=i.get("classification") if isinstance(i,dict) else None
        if not isinstance(c,dict) or c.get("scheme")!="CPV":return "incomplete"
        code=c.get("id")
        if not isinstance(code,str) or not re.fullmatch(r"[0-9]{8}(?:-[0-9])?",code):return "incomplete"
        out.add(code[:2])
    return next(iter(out)) if len(out)==1 else "multiple"

def tender_metrics(t):
    if not isinstance(t,dict):return {"method":"missing","tenderers":"missing","duration":"missing","cpv":"missing"}
    method=t.get("procurementMethod")
    method=method if isinstance(method,str) and method in METHODS else "missing_or_other"
    n=t.get("numberOfTenderers")
    count="missing" if n is None else "invalid" if type(n) is not int or n<0 else "zero" if n==0 else "one" if n==1 else "two_or_more"
    period=t.get("tenderPeriod")
    duration="missing";days=None
    if isinstance(period,dict) and period.get("startDate") is not None and period.get("endDate") is not None:
        try:
            days=(instant(period["endDate"])-instant(period["startDate"])).total_seconds()/86400
            duration="valid" if days>=0 else "negative"
        except (ValueError,OverflowError):duration="invalid"
    return {"method":method,"tenderers":count,"duration":duration,"days":days if duration=="valid" else None,"cpv":division(t)}

def latest_tenders(accepted):
    """Latest explicit tender object per accepted process; retain latest ties."""
    latest={};ties=set()
    for t,r,_ in accepted:
        if "tender" not in r:continue
        key=r["ocid"]
        previous=latest.get(key)
        if previous is not None and previous[0]==t:
            ties.add(key)
        else:
            ties.discard(key)
        latest[key]=(t,r.get("tender"))
    return latest,ties

def study(packages,cutoff):
    accepted,_=release_inventory(packages,cutoff)
    latest,ties=latest_tenders(accepted)
    by_release={(r["ocid"],r["id"]):r for _,r,_ in accepted}
    counts={k:Counter() for k in ("method","tenderers","duration","cpv")};days=[]
    for key,(_,t) in latest.items():
        if key in ties:continue
        m=tender_metrics(t)
        for k in counts:counts[k][m[k]]+=1
        if m.get("days") is not None:days.append(m["days"])
    base=analyse(packages,cutoff)
    buckets=defaultdict(lambda:{"awards":0,"amount":Decimal(0),"supplier_values":defaultdict(Decimal)})
    for obs in base["observations"]:
        r=by_release[(obs["ocid"],obs["release_id"])]
        t=r.get("tender")
        # Context must be explicit in the same release; no future tender context.
        m=tender_metrics(t);key=(obs["currency"],m["cpv"])
        b=buckets[key];v=Decimal(obs["amount"]);b["awards"]+=1;b["amount"]+=v
        a=next(x for x in r["awards"] if x["id"]==obs["award_id"])
        s=a.get("suppliers")
        supplier=party_key(s[0],r) if isinstance(s,list) and len(s)==1 else None
        if supplier:b["supplier_values"][supplier]+=v
    sectors=[]
    for (c,cpv),b in sorted(buckets.items()):
        v=list(b["supplier_values"].values());total=sum(v,Decimal(0))
        sectors.append({"currency":c,"cpv_division":cpv,"award_count":b["awards"],"value":str(b["amount"]),
                        "allocated_value":str(total),"allocated_hhi":float(sum((x/total)**2 for x in v)) if total else None,
                        "identified_suppliers":len(v)})
    if not (sum(x["award_count"] for x in sectors)==base["included_awards"]):raise AssertionError("sector reconciliation failed")
    for c,v in base["currency_summary"].items():
        if not (sum((Decimal(x["value"]) for x in sectors if x["currency"]==c),Decimal(0))==Decimal(v["observed_award_value"])):raise AssertionError("sector reconciliation failed")
    return {"explicit_tender_processes":len(latest)-len(ties),"ambiguous_tender_processes":len(ties),
            "tender_fields":{k:dict(v) for k,v in counts.items()},"valid_duration_count":len(days),
            "median_valid_duration_days":median(days) if days else None,"award_sectors":sectors,
            "scope":"Latest explicit tender object per process within observed window; not compiled tender history. Award sector uses same-release tender context, one CPV division only. One tenderer means published count equals one; missing is unknown. No inference of competition violations."}
