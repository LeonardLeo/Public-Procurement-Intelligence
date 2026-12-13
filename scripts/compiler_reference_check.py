"""Verify core compilation against the official, pinned standards examples.
This fetches standards documentation only, never a procurement data API.
"""
import hashlib,json
from pathlib import Path
from urllib.request import urlopen
from procurement.compiler import compile_process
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
    cases=[("worked_merge",[r for n in names for r in get(n)["releases"]],get("merged")["records"][0]["compiledRelease"])]
    for n in ("example02-object-record","example02-field-record","example03-record"):
        r=get(n)["records"][0];cases.append((n,r["releases"],r["compiledRelease"]))
    results=[]
    for name,rows,expected in cases:
        actual=compile_process(rows,schema,expected["date"])
        if actual!=expected:raise AssertionError("Reference mismatch: "+name)
        if compile_process(list(reversed(rows)),schema,expected["date"])!=expected:raise AssertionError("Order mismatch")
        results.append({"case":name,"releases":len(rows),"exact_match":True})
    out=Path("runs");out.mkdir(exist_ok=True)
    (out/"compiler-reference.json").write_text(json.dumps({"standard":"1.1.5","results":results,"scope":"Official worked examples; not publisher conformance"},indent=2))
    print("OCDS compiler: four official compiled examples matched exactly, both input orders")
if __name__=="__main__":main()
