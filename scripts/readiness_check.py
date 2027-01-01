"""Run separately from dependency-free regression tests."""
import json
from pathlib import Path
from procurement.competition_demo import fixture,CUTOFF
from procurement.lifecycle import aggregate
from procurement.readiness import lifecycle_rows,historical_rows,assess_rows,cohort_rows

def main():
    frozen=json.loads(Path("docs/evidence/record-history.json").read_text())
    rows=lifecycle_rows(aggregate(fixture(),CUTOFF))
    valid=assess_rows(rows)
    empirical=assess_rows(historical_rows(frozen["aggregate"]["groups"]))
    network=json.loads(Path("docs/evidence/cohort-network.json").read_text())
    counts,amounts=cohort_rows(network["aggregate"]["cohorts"])
    count_result=assess_rows(counts);money_result=assess_rows(amounts)
    assert count_result["assessment"]["status"]=="passed",count_result
    assert money_result["assessment"]["status"]=="passed",money_result
    assert len(counts)==6 and len(amounts)==12
    broken=[dict(r) for r in rows];broken[0]["total"]+=1
    corrupted=assess_rows(broken)
    duplicate=assess_rows(rows+[rows[0]])
    empty=assess_rows([])
    assert valid["version"]=="0.1.0"
    assert valid["assessment"]["status"]=="passed",valid
    assert empirical["assessment"]["status"]=="passed",empirical
    for result in (corrupted,duplicate,empty):
        assert result["assessment"]["status"]=="blocked",result
    result={"synthetic_lifecycle":valid,"frozen_history_arithmetic":empirical,
            "synthetic_corruption":corrupted,"synthetic_duplicate":duplicate,"empty":empty,
            "frozen_source_run":frozen["workflow_run"],"frozen_network_run":network["workflow_run"],
            "frozen_network_counts":count_result,"frozen_network_exact_pence":money_result,
            "scope":"Only the existing frozen aggregate identities are real-data checks; all lifecycle and fault scenarios are synthetic."}
    out=Path("runs");out.mkdir(exist_ok=True)
    (out/"readiness-check.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("Xplora readiness: four expected passes and all three expected blocks verified; 18 frozen network reconciliation rows")

if __name__=="__main__":main()
