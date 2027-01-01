"""Optional Xplora EDA profiles of fixed, non-identifying procurement projections."""
from collections import Counter
from decimal import Decimal
from importlib.metadata import version
from .core import release_inventory,instant

COLUMNS=("planning_object","tender_object","award_list","contract_list","buyer_object","party_list","award_objects","contract_objects")
MAX_ROWS=100000

def release_rows(packages,cutoff):
    accepted,inventory=release_inventory(packages,cutoff)
    if len(accepted)>MAX_ROWS:raise ValueError("Projection exceeds row budget")
    rows=[]
    for _,r,_ in accepted:
        def presence(key,kind):
            if key not in r:return "omitted"
            if r[key] is None:return "null"
            return "present" if isinstance(r[key],kind) else "invalid"
        row={k:presence(f,t) for k,f,t in (("planning_object","planning",dict),("tender_object","tender",dict),("award_list","awards",list),("contract_list","contracts",list),("buyer_object","buyer",dict),("party_list","parties",list))}
        for key,field in (("award_objects","awards"),("contract_objects","contracts")):
            row[key]=sum(isinstance(x,dict) for x in r[field]) if isinstance(r.get(field),list) else None
        rows.append(row)
    return rows,inventory

def field_profile(rows,columns):
    import pandas as pd
    from xplora_eda import analyse
    if not rows:return {"rows":0,"fields":{},"status":"unassessed_empty"}
    if len(rows)>MAX_ROWS:raise ValueError("Projection exceeds row budget")
    frame=pd.DataFrame(rows,columns=columns)
    original=frame.copy(deep=True)
    report=analyse(frame,include_values=False,max_input_rows=MAX_ROWS,max_input_cells=MAX_ROWS*len(columns))
    d=report.to_dict()
    if not frame.equals(original):raise AssertionError("EDA modified input")
    # Only expose field-level coverage, not inferred duplicate records, correlations,
    # row samples or generic anomaly recommendations.
    fields={}
    for name,info in d["fields"].items():
        result={k:info[k] for k in ("kind","missing","distinct")}
        if "numeric" in info:
            result["finite_count"]=info["numeric"]["finite_count"]
        fields[name]=result
    return {"rows":d["rows"],"fields":fields,"status":"profiled"}

def profile(packages,cutoff):
    rows,inventory=release_rows(packages,cutoff)
    counts={key:dict(Counter(row[key] for row in rows)) for key in COLUMNS[:6]}
    result=field_profile(rows,COLUMNS)
    if result["rows"]!=inventory.get("accepted_releases",0):raise AssertionError("Inventory and profile differ")
    for key in counts:
        if sum(counts[key].values())!=len(rows):raise AssertionError("Presence partition differs")
    return {"kind":"local_unverified_release_profile","as_of":cutoff,"engine":"xplora-automated-eda",
            "version":version("xplora-automated-eda"),"inventory":inventory,"presence":counts,"profile":result,
            "scope":"One row per accepted release, not distinct process or award. No identifiers, raw values, inferred duplicate records or population inference. Null and omitted fields stay separate."}

def recovered_profiles(cohorts):
    from .readiness import cohort_rows
    out=[]
    for cohort in cohorts:
        # One row per published joint identity category, never one row per award.
        rows=[]
        for r in cohort["identity_diagnostics"]:
            if r["currency"]!="GBP":raise ValueError("Expected GBP only")
            p=Decimal(r["value"])*100
            if not p.is_finite() or p!=p.to_integral_value() or not 0<=p<=2**53-1:raise ValueError("Invalid exact pence")
            if type(r["award_count"]) is not int or r["award_count"]<0:raise ValueError("Invalid count")
            rows.append({"award_count":r["award_count"],"value_pence":int(p)})
        result=field_profile(rows,("award_count","value_pence"))
        out.append({"day":cohort["day"],"category_profile":result})
    return {"kind":"frozen_identity_category_profiles","engine":"xplora-automated-eda","version":version("xplora-automated-eda"),
            "cohorts":out,"scope":"Separate profiles of aggregate category rows, not award-level distributions or cross-date inference."}

def main():
    import argparse,json
    from pathlib import Path
    from .competition_export import read_local_packages
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--as-of",required=True);p.add_argument("packages",nargs="+",type=Path)
    args=p.parse_args();instant(args.as_of)
    packages,manifest=read_local_packages(args.packages)
    report=profile(packages,args.as_of);report["inputs"]=manifest
    print(json.dumps(report,indent=2,allow_nan=False))

if __name__=="__main__":main()
