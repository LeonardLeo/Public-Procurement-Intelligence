"""Exact identifier network of included observations, with explicit denominator."""
from collections import Counter,defaultdict
from decimal import Decimal
from .core import analyse,release_inventory,party_key
from .identity import status,supplier_status

def analyse_network(packages,cutoff):
    baseline=analyse(packages,cutoff)
    accepted,_=release_inventory(packages,cutoff)
    by_release={(r["ocid"],r["id"]):r for _,r,_ in accepted}
    reasons=Counter();buyers=Counter();edges=defaultdict(Decimal);edge_counts=Counter()
    currency=defaultdict(lambda:defaultdict(Decimal));supplier_values=defaultdict(Decimal)
    identity_counts=Counter();identity_values=defaultdict(Decimal)
    for obs in baseline["observations"]:
        r=by_release[(obs["ocid"],obs["release_id"])]
        a=next(a for a in r["awards"] if a["id"]==obs["award_id"])
        c=obs["currency"];v=Decimal(obs["amount"]);currency[c]["observed"]+=v
        s=a.get("suppliers")
        supplier=party_key(s[0],r) if isinstance(s,list) and len(s)==1 else None
        buyer=party_key(r.get("buyer"),r)
        if not isinstance(s,list):reason="missing_or_invalid_supplier_list"
        elif len(s)==0:reason="empty_supplier_list"
        elif len(s)>1:reason="multiple_supplier_entries"
        elif supplier is None:reason="single_supplier_identifier_unresolved"
        else:reason="single_supplier_identifier_resolved"
        buyer_status=status(r.get("buyer"),r)
        seller_status=supplier_status(s,r)
        if buyer_status.startswith("resolved_")!=(buyer is not None) or seller_status.startswith("resolved_")!=(supplier is not None):
            raise AssertionError("Identity eligibility mismatch")
        identity_counts[(c,buyer_status,seller_status)]+=1
        identity_values[(c,buyer_status,seller_status)]+=v
        reasons[reason]+=1
        currency[c][reason]+=v
        buyers["resolved" if buyer else "unresolved"]+=1
        if supplier:
            supplier_values[(c,supplier)]+=v
        if buyer and supplier:
            edges[(c,buyer,supplier)]+=v
            edge_counts[(c,buyer,supplier)]+=1
            currency[c]["both_identified"]+=v
    results={}
    for c,values in currency.items():
        ss=[v for (cur,s),v in supplier_values.items() if cur==c]
        es={k:v for k,v in edges.items() if k[0]==c}
        bset={k[1] for k in es};sset={k[2] for k in es}
        total=sum(ss,Decimal(0));observed=values["observed"]
        expected=baseline["currency_summary"][c]
        if not (total==Decimal(expected["allocated_single_supplier_value"])):raise AssertionError("network reconciliation failed")
        if not (observed==Decimal(expected["observed_award_value"])):raise AssertionError("network reconciliation failed")
        if not (sum(es.values(),Decimal(0))==values["both_identified"]):raise AssertionError("network reconciliation failed")
        degrees=Counter(k[1] for k in es)
        results[c]={"observed_value":str(observed),"supplier_allocated_value":str(total),
                    "both_identified_value":str(values["both_identified"]),
                    "both_identified_value_fraction":float(values["both_identified"]/observed) if observed else None,
                    "identified_buyers_in_graph":len(bset),"identified_suppliers_in_graph":len(sset),"edges":len(es),
                    "graph_award_count":sum(edge_counts[k] for k in es),
                    "max_buyer_degree":max(degrees.values(),default=0),
                    "top_supplier_share_allocated":float(max(ss,default=Decimal(0))/total) if total else None,
                    "allocation_reason_value":{k:str(v) for k,v in values.items() if k in reasons}}
    if not (sum(reasons.values())==baseline["included_awards"]):raise AssertionError("network reconciliation failed")
    diagnostics=[]
    for (c,b,s),count in sorted(identity_counts.items()):
        diagnostics.append({"currency":c,"buyer_status":b,"supplier_status":s,"award_count":count,"value":str(identity_values[(c,b,s)])})
    if not (sum(row["award_count"] for row in diagnostics)==baseline["included_awards"]):raise AssertionError("network reconciliation failed")
    for c,summary in results.items():
        rows=[row for row in diagnostics if row["currency"]==c]
        if not (sum((Decimal(row["value"]) for row in rows),Decimal(0))==Decimal(summary["observed_value"])):raise AssertionError("network reconciliation failed")
        if not (sum((Decimal(row["value"]) for row in rows if row["supplier_status"].startswith("resolved_")),Decimal(0))==Decimal(summary["supplier_allocated_value"])):raise AssertionError("network reconciliation failed")
        if not (sum((Decimal(row["value"]) for row in rows if row["buyer_status"].startswith("resolved_") and row["supplier_status"].startswith("resolved_")),Decimal(0))==Decimal(summary["both_identified_value"])):raise AssertionError("network reconciliation failed")
    baseline.pop("observations")
    return {"baseline":baseline,"supplier_resolution_counts":dict(reasons),"buyer_resolution_counts":dict(buyers),
            "network_by_currency":results,"identity_diagnostics":diagnostics,"scope":"Graph edges require exact explicit buyer and single-supplier identifiers within the same observed release. No name matching, cross-scheme merging, fractional joint allocation, or inference of market-wide competition. Nodes and edges are not exported."}
