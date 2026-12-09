"""Predeclared systematic historical sample; separate daily cohorts."""
import json
from datetime import date,timedelta
from .source import acquire,schema_inventory
from .network import analyse_network
from .cohort_study import metadata
from .sector import study
# First Monday of each month, Jan-Dec 2024. Fixed before acquisition.
DAYS=tuple((date(2024,m,1)+timedelta(days=(-date(2024,m,1).weekday())%7)).isoformat() for m in range(1,13))
def main():
    result=[]
    for day in DAYS:
        packs,manifest=acquire(day)
        cutoff=day+"T23:59:59Z"
        result.append({"day":day,"acquisition":manifest,"metadata":metadata(packs,day),"schema":schema_inventory(packs),
                       "network":analyse_network(packs,cutoff),"sector":study(packs,cutoff)})
        print("Completed cohort",day,flush=True)
    print(json.dumps({"cohorts":result,"scope":"First Monday of each month in 2024, systematic sample, not representative or exhaustive. Daily award observations are not additive. No source records, entity names or identifiers exported."},indent=2,allow_nan=False))
if __name__=="__main__":main()
