"""Offline-only revalidation of the exact frozen search-page population."""
import argparse
import json
from pathlib import Path
from .competition_export import read_local_packages
from .cohort_study import metadata
from .source import schema_inventory
from .network import analyse_network
from .competition import study_competition
from .sector import study
from .lifecycle import aggregate
from .financial_projection import compare

EVIDENCE=Path(__file__).resolve().parents[1]/"docs"/"evidence"

def require(condition,message):
    if not condition:raise ValueError(message)

def verify(paths,expected,expected_identity):
    """Reject changed or incomplete inputs before deriving any new diagnostics."""
    day=expected["day"]
    require(expected_identity["day"]==day,"Frozen cohort mismatch")
    packages,manifest=read_local_packages(paths)
    pages=expected["acquisition"]["pages"]
    require(len(manifest)==len(pages),"Exact frozen page count required")
    for i,(got,want) in enumerate(zip(manifest,pages),1):
        require(got["index"]==want["page"]==i and
                all(got[k]==want[k] for k in ("sha256","bytes","release_count")),
                "Page bytes, order or release count differ from frozen evidence")
    require([p["sha256"] for p in pages]==expected_identity["source_page_sha256"],
            "Frozen identity fingerprints differ")
    cutoff=day+"T23:59:59Z"
    require(metadata(packages,day)==expected["metadata"],"Metadata reconciliation failed")
    require(schema_inventory(packages)==expected["schema"],"Schema reconciliation failed")
    network=analyse_network(packages,cutoff)
    identity=network.pop("identity_diagnostics")
    require(network==expected["network"],"Original network aggregate differs")
    require(identity==expected_identity["identity_diagnostics"],"Identity aggregate differs")
    return {"kind":"exact_frozen_search_page_revalidation","day":day,
            "matched_pages":len(pages),"inputs":manifest,
            "baseline_reproduced":True,"identity_reproduced":True,
            "competition":study_competition(packages,cutoff),"sector":study(packages,cutoff),
            "lifecycle":aggregate(packages,cutoff),
            "experimental_financial_projection":compare(packages,cutoff),
            "scope":"Exact supplied bytes match frozen search pages. Search cohorts only, not full record histories or twelve-window coverage. New diagnostics require review; no automatic publication or raw identifiers."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day",required=True,choices=("2024-06-03","2024-06-04","2024-06-05"))
    parser.add_argument("packages",nargs="+",type=Path)
    args=parser.parse_args()
    try:
        cohorts=json.loads((EVIDENCE/"cohort-network.json").read_text())["aggregate"]["cohorts"]
        recovered=json.loads((EVIDENCE/"identity-diagnostics-recovered.json").read_text())["cohorts"]
        result=verify(args.packages,next(x for x in cohorts if x["day"]==args.day),
                      next(x for x in recovered if x["day"]==args.day))
    except (OSError,ValueError,TypeError,KeyError,OverflowError):
        parser.exit(2,"Revalidation rejected: inputs or frozen aggregate do not match.\n")
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=="__main__":main()
