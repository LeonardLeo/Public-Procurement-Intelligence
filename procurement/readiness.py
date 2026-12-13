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

def cohort_rows(cohorts):
    """Separate GBP cohort rows, exact pence, no sum across days."""
    from decimal import Decimal
    def pence(value):
        amount=Decimal(value)*100
        if not amount.is_finite() or amount!=amount.to_integral_value() or not 0<=amount<=2**53-1:
            raise ValueError("Expected bounded exact GBP pence")
        return int(amount)
    def row(key,total,a,b=0,c=0):
        return {"population":key,"total":total,"part_a":a,"part_b":b,"part_c":c}
    count_rows=[];money_rows=[]
    for cohort in cohorts:
        day=cohort["day"];network=cohort["network"];base=network["baseline"]
        if set(base["currency_summary"])!={"GBP"} or set(network["network_by_currency"])!={"GBP"}:
            raise ValueError("Frozen GBP-only assessment requires exactly GBP")
        g=network["network_by_currency"]["GBP"];b=base["currency_summary"]["GBP"]
        reasons=g["allocation_reason_value"];counts=network["supplier_resolution_counts"]
        resolved="single_supplier_identifier_resolved"
        count_rows.append(row(day+" / all awards",base["included_awards"],sum(counts.values())))
        count_rows.append(row(day+" / unallocated awards",base["quality_flags"].get("unallocated_supplier_award",0),
                              sum(v for k,v in counts.items() if k!=resolved)))
        money_rows.append(row(day+" / award value",pence(b["observed_award_value"]),sum(pence(v) for v in reasons.values())))
        money_rows.append(row(day+" / allocated value",pence(b["allocated_single_supplier_value"]),pence(reasons.get(resolved,"0"))))
        money_rows.append(row(day+" / graph baseline",pence(b["observed_award_value"]),pence(g["observed_value"])))
        money_rows.append(row(day+" / graph allocation",pence(b["allocated_single_supplier_value"]),pence(g["supplier_allocated_value"])))
        if not pence(g["both_identified_value"])<=pence(g["supplier_allocated_value"])<=pence(g["observed_value"]):
            raise ValueError("Nested graph coverage mismatch")
    return count_rows,money_rows
