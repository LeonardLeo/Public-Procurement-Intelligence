"""Independent optional EDA smoke and coverage oracle."""
import json
from pathlib import Path
from procurement.eda_profile import profile,recovered_profiles
from procurement.competition_demo import fixture,CUTOFF

def main():
    result=profile(fixture(),CUTOFF)
    assert result["version"]=="0.1.0"
    assert result["profile"]["rows"]==10,result
    assert result["presence"]["tender_object"]=={"present":8,"omitted":1,"null":1},result
    assert result["presence"]["award_list"]=={"present":7,"omitted":3},result
    assert result["profile"]["fields"]["award_objects"]["missing"]==3,result
    assert result["profile"]["fields"]["award_objects"]["finite_count"]==7,result
    assert "fiction-" not in json.dumps(result)
    historical=json.loads(Path("docs/evidence/identity-diagnostics-recovered.json").read_text())
    frozen=recovered_profiles(historical["cohorts"])
    assert len(frozen["cohorts"])==3
    for c in frozen["cohorts"]:
        p=c["category_profile"]
        assert p["rows"]==6 and p["status"]=="profiled"
        assert all(v["missing"]==0 and v["finite_count"]==6 for v in p["fields"].values())
    report={"synthetic_release_profile":result,"historical_category_profiles":frozen,
            "historical_source_run":historical["workflow_run"],
            "scope":"Fictional release profile and three separate frozen category tables; no historical release-level profile."}
    out=Path("runs/eda-profile-check.json");out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("Xplora EDA: 10 fictional accepted releases and three six-row historical category profiles verified")

if __name__=="__main__":main()
