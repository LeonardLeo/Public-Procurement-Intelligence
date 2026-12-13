"""Optional Xplora assessment of aggregate arithmetic, with no data repair."""
from importlib.metadata import version

def lifecycle_rows(report):
    rows=[]
    for kind,h in sorted(report["histories"].items()):
        v=h["version_counts"]
        rows.append({"population":kind,"total":v.get("timestamp_groups",0),
                     "part_a":v.get("comparable_groups",0),"part_b":v.get("ambiguous_groups",0),
                     "part_c":v.get("invalid_groups",0)})
    patterns=report["stage_patterns"]
    rows.append({"population":"processes","total":report["accepted_processes"],
                 "part_a":sum(patterns.values()),"part_b":0,"part_c":0})
    rows.append({"population":"contract_references","total":report["contract_version_count"],
                 "part_a":sum(report["contract_award_reference"].values()),"part_b":0,"part_c":0})
    return rows

def historical_rows(groups):
    return [{"population":kind,"total":v.get("history_releases",0),
             "part_a":v.get("as_of_releases",0),"part_b":v.get("future_releases",0),
             "part_c":v.get("invalid_dates",0)} for kind,v in sorted(groups.items())]

def assess_rows(rows):
    import pandas as pd
    from xplora import ContractRule,AcceptanceRule,assess
    cols=["population","total","part_a","part_b","part_c"]
    # Reject invalid types rather than silently coercing floats, booleans or nulls.
    if any(set(r)!=set(cols) or not isinstance(r["population"],str) or not r["population"]
           or any(type(r[k]) is not int or not 0<=r[k]<=2**53-1 for k in cols[1:]) for r in rows):
        raise ValueError("Invalid aggregate assessment row")
    frame=pd.DataFrame(rows,columns=cols)
    for col in cols[1:]:frame[col]=frame[col].astype("int64")
    original=frame.copy(deep=True)
    rules=(AcceptanceRule("nonempty","minimum_rows",1),
           ContractRule("population_key","unique_key",("population",)),
           ContractRule("partition","sum_equals",("total","part_a","part_b","part_c")))
    result=assess(frame,rules)
    if not frame.equals(original):raise AssertionError("Assessment modified input")
    return {"engine":"xplora","version":version("xplora"),"assessment":result,
            "scope":"Read-only declared count identities, not evidence authenticity, completeness or publication approval."}
