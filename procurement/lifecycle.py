"""Observed lifecycle versions, not merged records or legal findings."""
from collections import Counter,defaultdict
from itertools import groupby
from .core import release_inventory,identifier,canonical

STATUS={
    "tender":{"planning","planned","active","cancelled","unsuccessful","complete","withdrawn"},
    "award":{"pending","active","cancelled","unsuccessful"},
    "contract":{"pending","active","cancelled","terminated"},
}
FIELDS={"tender":("status","tenderPeriod","value","numberOfTenderers"),
        "award":("status","date","value","suppliers"),
        "contract":("status","awardID","dateSigned","period","value","implementation")}
STAGES=("planning","tender","award","contract","implementation")

def status(kind,obj):
    if "status" not in obj:return "omitted"
    value=obj["status"]
    if value is None:return "null"
    return value if isinstance(value,str) and value in STATUS[kind] else "unknown_or_invalid"

def change(old,new,field):
    if field not in old and field not in new:return "both_omitted"
    if field not in new:return "now_omitted"
    if field not in old:return "newly_null" if new[field] is None else "newly_present"
    if canonical(old[field])==canonical(new[field]):return "unchanged"
    if new[field] is None:return "now_null"
    if old[field] is None:return "null_to_value"
    return "changed"

def keyed(release,field,quality):
    if field not in release:return {}
    values=release[field]
    if not isinstance(values,list):
        quality[field+"_invalid_list"]+=1
        return {}
    rows=defaultdict(list)
    for value in values:
        key=identifier(value.get("id")) if isinstance(value,dict) else None
        if key is None:quality[field+"_invalid_key"]+=1
        else:rows[key].append(value)
    quality[field+"_duplicate_keys"]+=sum(len(v)>1 for v in rows.values())
    return rows

def aggregate(packages,cutoff):
    accepted,inventory=release_inventory(packages,cutoff)
    quality=Counter();stage_patterns=Counter();link_counts=Counter()
    versions={k:Counter() for k in STATUS}
    transitions={k:Counter() for k in STATUS}
    changes={k:Counter() for k in STATUS}
    latest={k:Counter() for k in STATUS}
    distinct={k:0 for k in STATUS}
    repeated={k:0 for k in STATUS}
    accepted_processes=0;contract_versions=0
    # Inventory is date-first. Re-sort by process to handle each history independently.
    for _,process_rows in groupby(sorted(accepted,key=lambda x:(x[1]["ocid"],x[0],x[1]["id"])),key=lambda x:x[1]["ocid"]):
        accepted_processes+=1;stages=set();hist=defaultdict(list);prior_awards=set()
        for date,slice_rows in groupby(process_rows,key=lambda x:x[0]):
            batch=list(slice_rows);parsed=[];concurrent_awards=set()
            for _,r,_ in batch:
                awards=keyed(r,"awards",quality);contracts=keyed(r,"contracts",quality)
                concurrent_awards.update(awards)
                parsed.append((r,awards,contracts))
            for r,awards,contracts in parsed:
                if isinstance(r.get("planning"),dict):stages.add("planning")
                if "tender" in r:
                    if isinstance(r["tender"],dict):
                        stages.add("tender");hist[("tender","")].append((date,r["tender"]))
                    else:
                        quality["invalid_tender_object"]+=1
                        hist[("tender","")].append((date,None))
                if awards:stages.add("award")
                if contracts:stages.add("contract")
                for kind,rows in (("award",awards),("contract",contracts)):
                    for key,objects in rows.items():
                        for obj in objects:hist[(kind,key)].append((date,obj))
                        if kind!="contract":continue
                        for obj in objects:
                            contract_versions+=1
                            if isinstance(obj.get("implementation"),dict):stages.add("implementation")
                            aid=identifier(obj.get("awardID"))
                            if len(objects)>1:reason="ambiguous_contract_key"
                            elif aid is None:reason="missing_or_invalid_award_reference"
                            elif aid in awards:reason="same_release_unique_key" if len(awards[aid])==1 else "same_release_duplicate_key"
                            elif aid in prior_awards:reason="earlier_observed_key"
                            elif aid in concurrent_awards:reason="concurrent_other_release_only"
                            else:reason="not_observed_by_release"
                            link_counts[reason]+=1
            # Only evidence strictly earlier than the next timestamp enters this set.
            prior_awards.update(concurrent_awards)
        stage_patterns["+".join(s for s in STAGES if s in stages) or "none"]+=1
        for (kind,_),entries in hist.items():
            distinct[kind]+=1;repeated[kind]+=len(entries)>1
            previous=None;last="unavailable"
            for _,time_rows in groupby(entries,key=lambda x:x[0]):
                observations=[obj for _,obj in time_rows]
                versions[kind]["raw_observations"]+=len(observations)
                versions[kind]["timestamp_groups"]+=1
                if len(observations)!=1:
                    versions[kind]["ambiguous_groups"]+=1
                    previous=None;last="ambiguous";continue
                obj=observations[0]
                if obj is None:
                    versions[kind]["invalid_groups"]+=1
                    previous=None;last="invalid_object";continue
                versions[kind]["comparable_groups"]+=1
                last=status(kind,obj)
                if previous is not None:
                    transitions[kind][(status(kind,previous),last)]+=1
                    for field in FIELDS[kind]:
                        changes[kind][(field,change(previous,obj,field))]+=1
                previous=obj
            latest[kind][last]+=1
    if not (sum(stage_patterns.values())==accepted_processes):raise AssertionError("lifecycle reconciliation failed")
    if not (sum(link_counts.values())==contract_versions):raise AssertionError("lifecycle reconciliation failed")
    for kind in STATUS:
        if not (sum(latest[kind].values())==distinct[kind]):raise AssertionError("lifecycle reconciliation failed")
        if not (sum(changes[kind].values())==len(FIELDS[kind])*sum(transitions[kind].values())):raise AssertionError("lifecycle reconciliation failed")
    return {"accepted_processes":accepted_processes,"inventory":inventory,
            "stage_patterns":dict(sorted(stage_patterns.items())),"quality":{k:v for k,v in sorted(quality.items()) if v},
            "contract_version_count":contract_versions,"contract_award_reference":dict(sorted(link_counts.items())),
            "histories":{k:{"distinct_keys":distinct[k],"repeated_keys":repeated[k],
                "version_counts":dict(sorted(versions[k].items())),
                "latest_explicit_status":dict(sorted(latest[k].items())),
                "status_pairs":[{"from":a,"to":b,"count":n} for (a,b),n in sorted(transitions[k].items())],
                "field_changes":[{"field":f,"change":c,"count":n} for (f,c),n in sorted(changes[k].items())]} for k in STATUS},
            "scope":"Observed object versions only; no field carry-forward, compiled state, stage completion, spending or compliance inference. Ties and invalid objects break comparisons. Award references describe key observations, not validated foreign keys or award eligibility."}
