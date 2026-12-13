"""Transparent tender completeness and award-context diagnostics.

Process counts and monetary observations deliberately use distinct denominators.
No inferred bidder counts, market definitions, or legal compliance findings.
"""
from collections import Counter,defaultdict
from decimal import Decimal
from .core import analyse,release_inventory,party_key
from .sector import latest_tenders,tender_metrics

VALID_COUNTS={"zero","one","two_or_more"}
UNAVAILABLE={"method":"not_observed","tenderers":"not_observed","duration":"not_observed","cpv":"not_observed"}

def ratio(n,d):
    return n/d if d else None

def duration_band(days):
    if days==0:return "zero"
    if days<7:return "under_7"
    if days<30:return "7_to_under_30"
    if days<90:return "30_to_under_90"
    return "90_or_more"

def study_competition(packages,cutoff):
    accepted,inventory=release_inventory(packages,cutoff)
    processes={r["ocid"] for _,r,_ in accepted}
    latest,ties=latest_tenders(accepted)
    groups=defaultdict(Counter)
    coverage=Counter()
    bands=Counter()
    for process in sorted(processes):
        if process in ties:
            coverage["ambiguous_latest_tender"]+=1
            m=UNAVAILABLE
        elif process not in latest:
            coverage["no_explicit_tender"]+=1
            m=UNAVAILABLE
        else:
            tender=latest[process][1]
            if not isinstance(tender,dict):
                coverage["invalid_explicit_tender"]+=1
                m=UNAVAILABLE
            else:
                coverage["observed_tender_object"]+=1
                m=tender_metrics(tender)
                if m["duration"]=="valid":
                    bands[duration_band(m["days"])]+=1
        groups[m["method"]][m["tenderers"]]+=1
    rows=[]
    for method,counts in sorted(groups.items()):
        total=sum(counts.values())
        reported=sum(counts[k] for k in VALID_COUNTS)
        # A zero bidder count is valid published data, not evidence of a completed competitive event.
        rows.append({"method":method,"process_count":total,"reported_count":reported,
                     "reporting_fraction":ratio(reported,total),"one_count":counts["one"],
                     "one_fraction_of_reported":ratio(counts["one"],reported),
                     "count_categories":dict(sorted(counts.items()))})
    if not (sum(coverage.values())==len(processes)==sum(x["process_count"] for x in rows)):raise AssertionError("competition reconciliation failed")
    by_release={(r["ocid"],r["id"]):r for _,r,_ in accepted}
    baseline=analyse(packages,cutoff)
    buckets=defaultdict(lambda:{"count":0,"value":Decimal(0),"allocated":Decimal(0)})
    for obs in baseline["observations"]:
        release=by_release[(obs["ocid"],obs["release_id"])]
        tender=release.get("tender")
        m=tender_metrics(tender) if isinstance(tender,dict) else UNAVAILABLE
        k=(obs["currency"],m["method"],m["cpv"],m["tenderers"])
        b=buckets[k];amount=Decimal(obs["amount"])
        b["count"]+=1;b["value"]+=amount
        if obs["supplier_allocated"]:b["allocated"]+=amount
    awards=[{"currency":cur,"method":method,"cpv_division":cpv,"tenderers":tenderers,
             "award_count":b["count"],"value":str(b["value"]),"allocated_value":str(b["allocated"])}
            for (cur,method,cpv,tenderers),b in sorted(buckets.items())]
    if not (sum(x["award_count"] for x in awards)==baseline["included_awards"]):raise AssertionError("competition reconciliation failed")
    for cur,v in baseline["currency_summary"].items():
        subset=[x for x in awards if x["currency"]==cur]
        if not (sum((Decimal(x["value"]) for x in subset),Decimal(0))==Decimal(v["observed_award_value"])):raise AssertionError("competition reconciliation failed")
        if not (sum((Decimal(x["allocated_value"]) for x in subset),Decimal(0))==Decimal(v["allocated_single_supplier_value"])):raise AssertionError("competition reconciliation failed")
    reported=sum(x["reported_count"] for x in rows)
    return {"accepted_processes":len(processes),"process_coverage":dict(sorted(coverage.items())),
            "reported_tenderer_count_processes":reported,"reporting_fraction_all_processes":ratio(reported,len(processes)),
            "method_rows":rows,"valid_duration_count":sum(bands.values()),"duration_bands":dict(sorted(bands.items())),
            "award_context":awards,"included_awards":baseline["included_awards"],
            "currency_summary":baseline["currency_summary"],
            "scope":"Accepted processes with latest explicit tender objects; absent, invalid and tied objects stay unavailable. Published zero is counted as reported. One-tenderer fraction uses reported counts only. Duration bands are descriptive elapsed days, not regulatory thresholds. Award context is same-release only; amounts are published award observations, not expenditure."}
