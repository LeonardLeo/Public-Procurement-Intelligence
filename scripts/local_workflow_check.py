"""End-to-end offline CLI contract using explicitly fictional inputs."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from scripts.predictive_check import fixture,ASOF,SPLIT
from procurement.compiler import compile_process,version_process

def require(ok,msg):
    if not ok:raise AssertionError(msg)

def invoke(module,*args):
    p=subprocess.run([sys.executable,"-m",module,*map(str,args)],capture_output=True,text=True,check=True,timeout=120)
    return json.loads(p.stdout)

def write(path,value):
    path.write_text(json.dumps(value),encoding="utf-8");return path

def main():
    root=Path("runs");root.mkdir(exist_ok=True);checks=[]
    with tempfile.TemporaryDirectory(dir=root) as directory:
        d=Path(directory)
        data=write(d/"fictional-release.json",fixture()[0])
        common=("--as-of",ASOF,data)
        base=invoke("procurement",*common)
        require(base["included_awards"]==0 and len(base["inputs"])==1,"Aggregate CLI fixture contract");checks.append("aggregate_cli")
        competition=invoke("procurement.competition_export",*common)
        require(competition["competition"]["accepted_processes"]==360,"Competition CLI count");checks.append("competition_cli")
        ledger=d/"ledger.json"
        result=invoke("procurement.local_review","--as-of",ASOF,"--output",ledger,data)
        require(result["output_written"] and ledger.is_file(),"Private ledger CLI");checks.append("private_ledger_cli")
        preflight=invoke("procurement.research","--as-of",ASOF,"--split",SPLIT,data)
        require(preflight["preflight"]["training_eligible"] and preflight["preflight"]["partitions"]=={"train":240,"test":120},"Predictive preflight");checks.append("preflight_cli")
        evaluation=invoke("procurement.research","--as-of",ASOF,"--split",SPLIT,"--evaluate",data)
        require(evaluation["evaluation"]["metrics"]["logistic"]["accuracy"]==.85,"Predictive CLI");checks.append("model_cli")
        # Minimal local schema fixture for CLI behaviour; not a substitute for
        # separately executed official 1.1.5 reference examples.
        schema={"type":"object","required":["ocid","id","date","tag"],"properties":{
            "ocid":{"type":"string"},"id":{"type":"string","omitWhenMerged":True},
            "date":{"type":"string","format":"date-time","omitWhenMerged":True},
            "tag":{"type":"array","items":{"type":"string"},"omitWhenMerged":True},
            "tender":{"type":"object","properties":{"title":{"type":["string","null"]}}}}}
        rows=[{"ocid":"fiction-compiler","id":"1","date":"2024-01-01T00:00:00Z","tag":["tender"],"tender":{"title":"first"}},
              {"ocid":"fiction-compiler","id":"2","date":"2024-01-02T00:00:00Z","tag":["tenderUpdate"],"tender":{"title":"updated"}}]
        schema_file=write(d/"schema.json",schema);releases=write(d/"compile-input.json",{"version":"1.1","releases":rows})
        output=d/"compiled.json"
        compiled=invoke("procurement.compiler","--as-of",ASOF,"--schema",schema_file,"--output",output,"--versioned","--validate-output",releases)
        doc=json.loads(output.read_text())
        require(compiled["records_compiled"]==1 and doc["records"][0]["compiledRelease"]["tender"]["title"]=="updated","Compiled CLI")
        require(doc["schema_validation"]=="compiled_records_checked" and doc["schema_sha256"]==hashlib.sha256(schema_file.read_bytes()).hexdigest(),"Schema provenance")
        checks.append("compiler_cli")
        rec={"ocid":rows[0]["ocid"],"releases":rows,"compiledRelease":compile_process(rows,schema,ASOF),"versionedRelease":version_process(rows,schema,ASOF)}
        record_file=write(d/"records.json",{"version":"1.1","records":[rec]})
        comparison=invoke("procurement.research","--as-of",ASOF,"--schema",schema_file,record_file)
        require(comparison["reference_comparison"]["counts"]["compiled_exact_match"]==1 and comparison["reference_comparison"]["counts"]["versioned_exact_match"]==1,"Reference-only CLI")
        checks.append("reference_comparison_cli")
        for aggregate in (base,competition,preflight,evaluation,comparison):
            require("fiction-model" not in json.dumps(aggregate) and str(d) not in json.dumps(aggregate),"Identifier/path disclosure")
        checks.append("aggregate_privacy")
    report={"kind":"fictional_offline_workflow_check","checks":checks,"passed":len(checks),"scope":"CLI integration only; no procurement API requests, no empirical model performance or publisher conformance."}
    (root/"local-workflow-check.json").write_text(json.dumps(report,indent=2))
    print("Offline CLI workflow:",json.dumps(report))
if __name__=="__main__":main()
