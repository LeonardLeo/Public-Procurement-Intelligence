"""Compare the core OCDS 1.1.5 reference merger with conservative observations.

Study only: no extension-specific schema fetches or promotion to the primary engine.
No raw record, name, identifier or error payload in the output.
"""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json,warnings
from urllib.error import HTTPError,URLError
from ocdsmerge import Merger
from ocdsmerge.util import get_release_schema_url
from .core import analyse,release_inventory,instant,party_key
from .record_probe import selection,fetch_record,record_releases,CATEGORIES,CUTOFF
from .source import acquire

def compare(releases,merger,cutoff=CUTOFF):
    data=[{"releases":releases}]
    accepted,counts=release_inventory(data,cutoff)
    if counts.get("invalid_release",0) or counts.get("conflicting_release_keys",0):
        return Counter({"quarantined_or_invalid_history":1})
    if not accepted:return Counter({"no_as_of_release":1})
    chronological=[r for _,r,_ in accepted]
    if len({instant(r["date"]) for r in chronological})!=len(chronological):
        return Counter({"same_time_history_not_compared":1})
    left=analyse(data,cutoff)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        compiled=merger.create_compiled_release(deepcopy(chronological))
    if not isinstance(compiled,dict) or compiled.get("ocid")!=chronological[0]["ocid"]:
        raise ValueError("Compiled process mismatch")
    # Assign explicit metadata only for the observation engine adapter; this
    # does not alter the reference merger's financial or party fields.
    compiled={**compiled,"date":chronological[-1]["date"],"id":"compiled-study","ocid":chronological[0]["ocid"]}
    right=analyse([{"releases":[compiled]}],cutoff)
    a={x["award_id"]:x for x in left["observations"]}
    b={x["award_id"]:x for x in right["observations"]}
    out=Counter({"compared_records":1,"as_of_releases":len(chronological),
                 "explicit_awards":len(a),"compiled_awards":len(b),"warnings":len(caught),
                 "only_explicit":len(a.keys()-b.keys()),"only_compiled":len(b.keys()-a.keys()),
                 "matched_award_keys":len(a.keys()&b.keys())})
    for aid in a.keys()&b.keys():
        u,v=a[aid],b[aid]
        if u["currency"]!=v["currency"] or Decimal(u["amount"])!=Decimal(v["amount"]):
            out["matched_value_or_currency_difference"]+=1
        if u["supplier_allocated"]!=v["supplier_allocated"]:
            out["matched_allocation_eligibility_difference"]+=1
    return out

def main():
    merger=Merger(get_release_schema_url("1__1__5"))
    packages,meta=acquire("2024-06-03")
    result={k:Counter() for k in CATEGORIES};total=0
    for tag,ocid in selection(packages):
        out=result[tag];out["requested"]+=1
        try:
            doc,n=fetch_record(ocid);total+=n
            if total>128*1024*1024:raise RuntimeError("Record total budget exceeded")
            releases=record_releases(doc,ocid)
            out.update(compare(releases,merger))
        except HTTPError as e:out["http_"+str(e.code)]+=1
        except URLError:out["network_error"]+=1
        except Exception:out["validation_or_merge_failure"]+=1
    # Characterize known null discrepancy separately from empirical records.
    a={"ocid":"ocds-demo-1","id":"a","date":"2024-06-01T00:00:00Z","tag":["award"],"initiationType":"tender","awards":[{"id":"a","status":"active","value":{"amount":100,"currency":"GBP"}}]}
    b={"ocid":"ocds-demo-1","id":"b","date":"2024-06-02T00:00:00Z","tag":["award"],"initiationType":"tender","awards":[{"id":"a","value":None}]}
    null_object=compare([a,b],merger)
    b["awards"][0]["value"]={"amount":None}
    null_scalar=compare([a,b],merger)
    report={"null_characterization":{"object":dict(null_object),"scalar":dict(null_scalar)},"source":meta,"reference_library":"ocdsmerge==0.8.0","schema":"OCDS core 1.1.5 (no extension schema patches)",
            "record_response_bytes":total,"groups":{k:dict(v) for k,v in result.items()},
            "scope":"Same bounded deterministic process sample; only as-of releases used, same-time histories withheld. Compare award inclusion, amount/currency and allocation eligibility against core-schema reference compilation. No proof of publisher completeness or extension conformity. No compiled record or identifier exported."}
    print(json.dumps(report,indent=2,allow_nan=False))
    if sum(v["compared_records"] for v in result.values())==0:raise SystemExit("No comparable histories")
if __name__=="__main__":main()
