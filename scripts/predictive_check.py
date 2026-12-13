"""Fictional end-to-end BuildML evaluation. No historical performance claim."""
import json,random
from datetime import datetime,timedelta,timezone
from pathlib import Path
from procurement.predictive import extract,evaluate
ASOF="2025-01-01T00:00:00Z";SPLIT="2024-07-01T00:00:00Z"
def fixture():
    rng=random.Random(23);rows=[]
    for i in range(360):
        date=datetime(2024,1,1,tzinfo=timezone.utc)+timedelta(days=i%80+(190 if i>=240 else 0))
        method="open" if i%2 else "direct";label=rng.random()<(0.80 if method=="open" else .25)
        key=f"fiction-model-{i}";buyer={"identifier":{"scheme":"DEMO","id":"buyer"}}
        rows.extend([{"ocid":key,"id":"t","tag":["tender"],"date":date.isoformat(),"buyer":buyer,"tender":{"procurementMethod":method,"value":{"amount":1000+100*(i%20),"currency":"GBP"}}},
                     {"ocid":key,"id":"a","tag":["award"],"date":(date+timedelta(days=20)).isoformat(),"awards":[{"id":"a","status":"active","suppliers":[{"identifier":{"scheme":"DEMO","id":"supplier"}}] if label else [{"id":"unresolved"}]}]}])
    return [{"releases":rows}]
def main():
    rows,excluded=extract(fixture(),ASOF)
    report=evaluate(rows,SPLIT,"fictional_predictive_demonstration");report["excluded"]=excluded
    # Later cohorts must fully mature by the observation cutoff.
    assert report["train"]==240 and report["test"]>=30,report
    assert report["metrics"]["logistic"]["accuracy"]>report["metrics"]["prior_baseline"]["accuracy"],report
    assert all(sum(sum(r) for r in v["confusion_matrix"])==report["test"] for v in report["metrics"].values())
    assert report["metrics"]["logistic"]["brier"]<report["metrics"]["prior_baseline"]["brier"],report
    out=Path("runs");out.mkdir(exist_ok=True)
    (out/"predictive-check.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    print("Fictional BuildML temporal evaluation:",json.dumps(report))
if __name__=="__main__":main()
