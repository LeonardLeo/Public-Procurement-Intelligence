"""Restricted, experimental financial projection of observed award histories.

This is not an OCDS compiler. Supplier arrays, parties, extensions and contract
state are intentionally outside its scope. Never use its output as expenditure.
"""
from collections import Counter,defaultdict
from decimal import Decimal
from itertools import groupby
from .core import release_inventory,identifier,money,analyse

def currency_code(value):
    return isinstance(value,str) and len(value)==3 and value.isascii() and value.isalpha() and value.isupper()

def apply_award(state,patch):
    """Omission retains; explicit null deletes; amount/currency merge separately."""
    for field in ("status","date"):
        if field in patch:
            value=patch[field]
            if value is None:state.pop(field,None)
            elif isinstance(value,str):state[field]=value
            else:raise ValueError("Invalid scalar")
    if "value" in patch:
        value=patch["value"]
        if value is None:state.pop("value",None)
        elif isinstance(value,dict):
            if value:
                target=state.setdefault("value",{})
                if ("currency" in value and value["currency"] is not None and "amount" in target
                    and value["currency"]!=target.get("currency") and "amount" not in value):
                    raise ValueError("Currency changed without a fresh amount")
                for field in ("amount","currency"):
                    if field not in value:continue
                    v=value[field]
                    if v is None:target.pop(field,None)
                    elif field=="amount" and money(v) is not None:target[field]=v
                    elif field=="currency" and currency_code(v):target[field]=v
                    else:raise ValueError("Invalid financial field")
        else:raise ValueError("Invalid value object")

def projection(packages,cutoff):
    accepted,inventory=release_inventory(packages,cutoff)
    compiled={};blocked=set();reasons=Counter()
    processes=sorted(accepted,key=lambda x:(x[1]["ocid"],x[0],x[1]["id"]))
    for ocid,group in groupby(processes,key=lambda x:x[1]["ocid"]):
        states={};failure=None
        for _,batch in groupby(group,key=lambda x:x[0]):
            touched=set()
            for _,r,_ in batch:
                if "awards" not in r:continue
                awards=r["awards"]
                # Whole-array null semantics and source-specific deletion are not
                # inferred. Withhold rather than construct a possibly false state.
                if not isinstance(awards,list):
                    failure="invalid_or_null_award_array";break
                for patch in awards:
                    aid=identifier(patch.get("id")) if isinstance(patch,dict) else None
                    if aid is None:
                        failure="invalid_award_key";break
                    if aid in touched:
                        failure="ambiguous_award_timestamp";break
                    touched.add(aid)
                    try:apply_award(states.setdefault(aid,{}),patch)
                    except ValueError:
                        failure="invalid_financial_patch";break
                if failure:break
            if failure:break
        if failure:
            blocked.add(ocid);reasons[failure]+=1
        else:
            for aid,state in states.items():compiled[(ocid,aid)]=state
    return compiled,blocked,dict(reasons),inventory

def eligible(state):
    value=state.get("value",{})
    amount=money(value.get("amount"))
    cur=value.get("currency")
    if state.get("status")=="active" and amount is not None and currency_code(cur):return cur,amount
    return None

def compare(packages,cutoff):
    compiled,blocked,reasons,inventory=projection(packages,cutoff)
    baseline=analyse(packages,cutoff)
    explicit={(r["ocid"],r["award_id"]):(r["currency"],Decimal(r["amount"])) for r in baseline["observations"] if r["ocid"] not in blocked}
    reconstructed={k:v for k,state in compiled.items() if (v:=eligible(state)) is not None}
    categories=Counter()
    totals=defaultdict(lambda:defaultdict(Decimal))
    for key in sorted(set(explicit)|set(reconstructed)):
        old=explicit.get(key);new=reconstructed.get(key)
        category=("equal" if old==new else "explicit_only" if new is None else
                  "projection_only" if old is None else "different_currency" if old[0]!=new[0] else "different_amount")
        categories[category]+=1
        if old:totals[old[0]]["explicit"]+=old[1]
        if new:totals[new[0]]["projection"]+=new[1]
    if not (sum(categories.values())==len(set(explicit)|set(reconstructed))):raise AssertionError("financial_projection reconciliation failed")
    return {"kind":"experimental_financial_projection_comparison","as_of":cutoff,
            "accepted_releases":inventory.get("accepted_releases",0),
            "withheld_processes":len(blocked),"withheld_reasons":reasons,
            "explicit_awards_in_comparison":len(explicit),"projected_awards_in_comparison":len(reconstructed),
            "explicit_awards_withheld":baseline["included_awards"]-len(explicit),
            "comparison_counts":dict(sorted(categories.items())),
            "currency_comparison":{c:{"explicit":str(v["explicit"]),"projection":str(v["projection"])} for c,v in sorted(totals.items())},
            "scope":"Experimental status/amount/currency projection only, compared on non-withheld processes. No supplier allocation, full record conformance, coverage, spending or legal claim. Source-specific partial update semantics are not validated."}
