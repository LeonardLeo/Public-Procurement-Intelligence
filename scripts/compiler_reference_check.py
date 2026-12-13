"""Verify core compilation against the official, pinned standards examples.
This fetches standards documentation only, never a procurement data API.
"""
import copy,hashlib,json
from pathlib import Path
from urllib.request import urlopen
from procurement.compiler import compile_process,version_process
from procurement.source import strict_json

ROOT="https://raw.githubusercontent.com/open-contracting/standard/af0d0d41c64be26d8bbd57dcca8b474937e5851c/"
# Pinned git blobs obtained from the standard's 1.1.5 tag.
FILES={
"schema/release-schema.json":"38a70b5c58c42a24ae609b92f0dcb82618f742bb",
"merge-tender-1":"9a36921fcfe6e53eca87f443ba883fa51fcc90e6",
"merge-tender-2":"69effb42c4a089c141caa09cf2a8ea2f81895c21",
"merge-tender-3":"d4636425312a67d3eaeec294baf288f0272d2bf7",
"merge-award-1":"585671d75489d6532d28ea47b2f43e3bb0b9c614",
"merge-award-2":"41173c9f44ba586774bf09cba9adf7577863c7b7",
"merged":"c607b3d805710eaec4cfa1ed95dafcbf81e12686",
"versioned":"4c50dbb942025c5131e80cb0240d33ed626451f7",
"example02-object-record":"251fba5e1dcfc02c2c7300edab7227d93e50fbc3",
"example02-field-record":"ea7f0d602a7440988b0cab165ac5ad1281b6dc38",
"example03-record":"8a8cda735bbb6eb7f8e055a68d50d2910536ebbe"}
def get(name):
    if name not in FILES:raise ValueError("Unknown standards fixture")
    path=name if name.startswith("schema/") else "docs/examples/merging/"+name+".json"
    with urlopen(ROOT+path,timeout=30) as f:raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError("Reference exceeds budget")
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()!=FILES[name]:
        raise ValueError("Reference fingerprint mismatch")
    return strict_json(raw)
def main():
    schema=get("schema/release-schema.json")
    names=["merge-tender-1","merge-tender-2","merge-tender-3","merge-award-1","merge-award-2"]
    cases=[("worked_merge",[r for n in names for r in get(n)["releases"]],get("merged")["records"][0]["compiledRelease"],get("versioned")["records"][0]["versionedRelease"])]
    for n in ("example02-object-record","example02-field-record","example03-record"):
        r=get(n)["records"][0];cases.append((n,r["releases"],r["compiledRelease"],r["versionedRelease"]))
    results=[]
    for name,rows,expected,versioned in cases:
        profile=schema;compatibility=False
        if name=="example02-object-record":
            # Official example uses amendsReleaseId, not core amendsReleaseID.
            # Prove strict rejection first; permit only in this comparison.
            try:compile_process(rows,schema,expected["date"])
            except ValueError as exc:
                if "Unknown schema field" not in str(exc):raise
            else:raise AssertionError("Expected core schema rejection")
            profile=copy.deepcopy(schema)
            profile["definitions"]["Amendment"]["properties"]["amendsReleaseId"]={"type":["string","null"]}
            compatibility=True
        tied=name=="example02-field-record"
        if tied:
            try:compile_process(rows,profile,expected["date"])
            except ValueError as exc:
                if "Ambiguous release timestamp" not in str(exc):raise
            else:raise AssertionError("Expected strict tie rejection")
        # The field-deletion example supplies an explicit chronological tie order.
        # Reversing equal-time releases is not an equivalent ordering.
        for order in ((rows,) if tied else (rows,list(reversed(rows)))):
            if compile_process(order,profile,expected["date"],reviewed_equal_date_order=tied)!=expected:raise AssertionError("Compiled reference mismatch: "+name)
            if version_process(order,profile,expected["date"],reviewed_equal_date_order=tied)!=versioned:raise AssertionError("Versioned reference mismatch: "+name)
        results.append({"case":name,"releases":len(rows),"compiled_exact":True,"versioned_exact":True,"example_only_compatibility":compatibility,"reviewed_tie_order":tied})
    out=Path("runs");out.mkdir(exist_ok=True)
    (out/"compiler-reference.json").write_text(json.dumps({"standard":"1.1.5","results":results,"scope":"Official worked examples; not publisher conformance"},indent=2))
    print("OCDS compiler: four official cases matched compiled and versioned output; two strict, one spelling compatibility, one reviewed tie order")
if __name__=="__main__":main()
