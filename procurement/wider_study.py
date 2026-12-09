"""Predeclared systematic historical sample with durable aggregate checkpoints."""
import json,argparse,time
from datetime import date,timedelta
from pathlib import Path
from urllib.error import HTTPError,URLError
from .source import acquire,schema_inventory
from .network import analyse_network
from .cohort_study import metadata
from .sector import study
DAYS=tuple((date(2024,m,1)+timedelta(days=(-date(2024,m,1).weekday())%7)).isoformat() for m in range(1,13))
PROTOCOL="systematic-first-mondays-2024-v1"
def collect(path,fetch=acquire,pause=time.sleep):
    if path.exists():
        report=json.loads(path.read_text())
        if report.get("protocol")!=PROTOCOL or report.get("planned_days")!=list(DAYS):raise ValueError("Checkpoint protocol mismatch")
        if [x["day"] for x in report["cohorts"]]!=list(DAYS[:len(report["cohorts"])]):raise ValueError("Checkpoint chronology mismatch")
    else:report={"protocol":PROTOCOL,"planned_days":list(DAYS),"cohorts":[],"scope":"First Mondays, separate daily cohorts, not representative or exhaustive. No additive spending total or raw records."}
    def save():
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(report,indent=2,allow_nan=False));tmp.replace(path)
    for day in DAYS[len(report["cohorts"]):]:
        try:packs,manifest=fetch(day)
        except HTTPError as e:
            report["stop"]={"day":day,"reason":"http_"+str(e.code)}
            save();return report
        except (URLError,TimeoutError):
            report["stop"]={"day":day,"reason":"network_error"}
            save();return report
        cutoff=day+"T23:59:59Z"
        report["cohorts"].append({"day":day,"acquisition":manifest,"metadata":metadata(packs,day),"schema":schema_inventory(packs),"network":analyse_network(packs,cutoff),"sector":study(packs,cutoff)})
        report["stop"]={"reason":"checkpoint"};save()
        if day!=DAYS[-1]:pause(5)
    report["stop"]={"reason":"all_planned_windows_retrieved"};save();return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--checkpoint",type=Path,default=Path("runs/wider-study.json"));a=p.parse_args()
    report=collect(a.checkpoint)
    print(json.dumps({"completed_windows":len(report["cohorts"]),"stop":report["stop"]},indent=2))
if __name__=="__main__":main()
