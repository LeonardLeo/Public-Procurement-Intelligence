"""Analyse local OCDS release packages without network or raw-data publication."""
import argparse
import hashlib
import json
from pathlib import Path
from .competition import study_competition
from .core import instant
from .network import analyse_network
from .sector import study
from .lifecycle import aggregate as lifecycle
from .financial_projection import compare as financial_projection
from .source import MAX_BYTES,MAX_TOTAL

def unique_pairs(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError("Duplicate JSON key")
        out[key]=value
    return out

def invalid_constant(value):
    raise ValueError("Non-finite JSON number")

def read_local_packages(paths):
    paths=list(paths)
    if not 1<=len(paths)<=12:raise ValueError("Expected 1–12 local package files")
    packages=[];manifest=[];total=0;seen=set()
    for path in paths:
        path=Path(path)
        if not path.is_file():raise ValueError("Input must be a regular local file")
        with path.open("rb") as stream:raw=stream.read(MAX_BYTES+1)
        total+=len(raw)
        if len(raw)>MAX_BYTES or total>MAX_TOTAL:raise ValueError("Input byte budget exceeded")
        digest=hashlib.sha256(raw).hexdigest()
        if digest in seen:raise ValueError("Repeated package bytes")
        seen.add(digest)
        p=json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=invalid_constant)
        if not isinstance(p,dict) or not isinstance(p.get("releases"),list):
            raise ValueError("Expected OCDS release package")
        packages.append(p)
        manifest.append({"index":len(packages),"bytes":len(raw),"sha256":digest,"release_count":len(p["releases"])})
    return packages,manifest

def export(paths,cutoff):
    instant(cutoff)
    packages,manifest=read_local_packages(paths)
    return {"kind":"local_unverified_aggregate","as_of":cutoff,"inputs":manifest,
            "competition":study_competition(packages,cutoff),"sector":study(packages,cutoff),
            "identity":analyse_network(packages,cutoff)["identity_diagnostics"],
            "lifecycle":lifecycle(packages,cutoff),
            "experimental_financial_projection":financial_projection(packages,cutoff),
            "scope":"Local supplied files only; fingerprints verify byte identity, not source authenticity, date coverage or rights. Review before sharing. No raw releases or party identifiers exported."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--as-of",required=True)
    p.add_argument("packages",nargs="+",type=Path)
    args=p.parse_args()
    try:result=export(args.packages,args.as_of)
    except (ValueError,OSError,TypeError,OverflowError) as exc:
        p.exit(2,"Local export rejected: invalid input or unreadable package.\n")
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=="__main__":main()
