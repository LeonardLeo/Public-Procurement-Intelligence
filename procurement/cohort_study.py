"""Predeclared separate daily publication windows, aggregate output only."""
import json,time,argparse
from collections import Counter
from .source import acquire,schema_inventory,MIN_REQUEST_INTERVAL
from .network import analyse_network
from .core import instant
DAYS=("2024-06-03","2024-06-04","2024-06-05")
OGL={"https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/","http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"}
def metadata(packages,day):
    out=Counter()
    for p in packages:
        licence=p.get("license")
        out["ogl_v3_packages" if isinstance(licence,str) and licence in OGL else "unrecognised_licence_packages"]+=1
        out["version_1_1_packages" if p.get("version")=="1.1" else "other_version_packages"]+=1
        for r in p["releases"]:
            try:t=instant(r["date"])
            except (ValueError,TypeError,KeyError):out["invalid_release_dates"]+=1;continue
            out["release_date_matches_window" if t.date().isoformat()==day else "release_date_outside_window"]+=1
    return dict(out)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-source-terms",action="store_true",required=True);p.parse_args()
    results=[]
    for i,day in enumerate(DAYS):
        if i:time.sleep(MIN_REQUEST_INTERVAL)
        packs,manifest=acquire(day)
        results.append({"day":day,"acquisition":manifest,"metadata":metadata(packs,day),"schema":schema_inventory(packs),
                        "network":analyse_network(packs,day+"T23:59:59Z")})
    print(json.dumps({"cohorts":results,"scope":"Three separate daily search cohorts; not additive totals because processes and awards may recur across windows. Acquisition is retrospective and coverage unverified. Source metadata is classified, not a complete rights audit."},indent=2,allow_nan=False))
if __name__=="__main__":main()
