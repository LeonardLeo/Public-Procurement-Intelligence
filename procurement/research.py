"""Offline research preflight and reference comparison for supplied OCDS histories.

Never downloads, follows release links, emits identifiers or publishes results.
"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
from .source import strict_json,MAX_BYTES,MAX_TOTAL
from .core import identifier,instant,release_inventory,canonical
from .compiler import compile_process,version_process
from .predictive import extract,partition,evaluate,HORIZON

def load_histories(paths):
    paths=list(paths)
    if not 1<=len(paths)<=12:raise ValueError("Expected 1–12 local files")
    packages=[];records=[];manifest=[];seen=set();total=0;record_keys=set()
    for path in paths:
        p=Path(path)
        if not p.is_file():raise ValueError("Expected regular local file")
        with p.open("rb") as f:raw=f.read(MAX_BYTES+1)
        total+=len(raw);digest=hashlib.sha256(raw).hexdigest()
        if len(raw)>MAX_BYTES or total>MAX_TOTAL or digest in seen:raise ValueError("Input size or duplicate bytes")
        seen.add(digest);doc=strict_json(raw)
        if not isinstance(doc,dict) or ("records" in doc)==("releases" in doc):raise ValueError("Expected one package type")
        if "records" in doc:
            if not isinstance(doc["records"],list):raise ValueError("Invalid records")
            rows=[]
            for record in doc["records"]:
                if not isinstance(record,dict) or not identifier(record.get("ocid")):raise ValueError("Invalid record")
                key=record["ocid"]
                if key in record_keys:raise ValueError("Repeated record history")
                record_keys.add(key)
                history=record.get("releases")
                if not isinstance(history,list) or not history:raise ValueError("Embedded releases required")
                for r in history:
                    if not isinstance(r,dict) or r.get("ocid")!=key or not isinstance(r.get("tag"),list) or not r["tag"] or "compiled" in r["tag"] or "url" in r:
                        raise ValueError("Embedded release history required; no linked or compiled substitutes")
                    instant(r.get("date"))
                rows.extend(history)
                records.append((record,doc.get("version"),bool(doc.get("extensions"))))
            package_kind="record_package"
        else:
            rows=doc["releases"]
            if not isinstance(rows,list):raise ValueError("Invalid releases")
            package_kind="release_package"
        packages.append({"releases":rows})
        manifest.append({"index":len(manifest)+1,"sha256":digest,"bytes":len(raw),"kind":package_kind,"releases":len(rows)})
    if len({m['kind'] for m in manifest})>1:raise ValueError('Do not combine release and record package populations')
    return packages,records,manifest

def preflight(packages,cutoff,split):
    accepted,inventory=release_inventory(packages,cutoff)
    rows,excluded=extract(packages,cutoff)
    boundary=instant(split)
    if boundary>=instant(cutoff):raise ValueError("Split must precede cutoff")
    counts=Counter()
    classes={"train":Counter(),"test":Counter()}
    for r in rows:
        if r["start"]<boundary:
            group="train" if r["start"]+HORIZON<boundary and r["label_date"]<boundary else "purged"
        else:group="test"
        counts[group]+=1
        if group in classes:classes[group][str(r["y"])]+=1
    try:partition(rows,split)
    except ValueError:eligible=False
    else:eligible=True
    report={"inventory":inventory,"accepted_processes":len({r["ocid"] for _,r,_ in accepted}),
            "labelled_processes":len(rows),"excluded_processes":excluded,"partitions":dict(counts),
            "class_counts":{k:dict(v) for k,v in classes.items()},"training_eligible":eligible,
            "scope":"Eligibility only; no guarantee of complete followup, representative data, source rights or predictive validity."}
    return report,rows

def compare_records(records,schema,cutoff):
    limit=instant(cutoff);counts=Counter()
    for record,version,extensions in records:
        counts["records_supplied"]+=1
        if version!="1.1" or extensions:
            counts["unsupported_version_or_extensions"]+=1;continue
        expected=record.get("compiledRelease")
        if not isinstance(expected,dict):
            counts["missing_compiled_reference"]+=1;continue
        try:
            date=instant(expected.get("date"))
            if date>limit or max(instant(r["date"]) for r in record["releases"])!=date:
                counts["reference_cutoff_incompatible"]+=1;continue
            actual=compile_process(record["releases"],schema,expected["date"])
        except (ValueError,TypeError,KeyError,OverflowError):
            counts["strict_compilation_rejected"]+=1;continue
        counts["compiled_exact_match" if canonical(actual)==canonical(expected) else "compiled_difference"]+=1
        expected_versioned=record.get("versionedRelease")
        if not isinstance(expected_versioned,dict):
            counts["missing_versioned_reference"]+=1;continue
        try:actual_versioned=version_process(record["releases"],schema,expected["date"])
        except (ValueError,TypeError,KeyError,OverflowError):
            counts["versioned_rejected"]+=1;continue
        counts["versioned_exact_match" if canonical(actual_versioned)==canonical(expected_versioned) else "versioned_difference"]+=1
    return {"counts":dict(counts),"scope":"Exact equality against supplied publisher reference objects at matching cutoff. No field values or identities exported; agreement is not proof of standards conformance or authenticity."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--as-of",required=True);p.add_argument("--split",help="Required for predictive preflight or evaluation")
    p.add_argument("--schema",type=Path);p.add_argument("--evaluate",action="store_true")
    p.add_argument("packages",nargs="+",type=Path);a=p.parse_args()
    if not a.split and (not a.schema or a.evaluate):p.error("Provide --split for predictive preflight or --schema for compiler comparison")
    try:
        instant(a.as_of)
        packages,records,manifest=load_histories(a.packages)
        result={"kind":"local_unverified_research_preflight","as_of":a.as_of,"inputs":manifest}
        if a.split:
            report,rows=preflight(packages,a.as_of,a.split)
            result.update(split=a.split,preflight=report)
        if a.schema:
            if not a.schema.is_file():raise ValueError("Expected local schema")
            with a.schema.open("rb") as f:raw=f.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise ValueError("Schema too large")
            if not records:raise ValueError("Reference comparison requires record packages")
            result["schema_sha256"]=hashlib.sha256(raw).hexdigest()
            result["reference_comparison"]=compare_records(records,strict_json(raw),a.as_of)
        if a.evaluate:
            if not report["training_eligible"]:raise ValueError("Insufficient temporal population")
            result["evaluation"]=evaluate(rows,a.split,"local_unverified_predictive_research")
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,TypeError,KeyError,OverflowError,ImportError):
        p.exit(2,"Research preflight rejected: invalid inputs, insufficient evaluation population or missing dependency.\n")
if __name__=="__main__":main()
