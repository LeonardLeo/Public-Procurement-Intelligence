"""Read bounded local release packages and print aggregate report."""
import argparse,json
from pathlib import Path
from .core import analyse
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--as-of",required=True);p.add_argument("packages",nargs="+",type=Path);a=p.parse_args()
    if len(a.packages)>100:p.error("At most 100 packages")
    packages=[];total=0
    for path in a.packages:
        with path.open("rb") as f:raw=f.read(16*1024*1024+1)
        total+=len(raw)
        if len(raw)>16*1024*1024 or total>128*1024*1024:p.error("Input exceeds size limits")
        doc=json.loads(raw);packages.append(doc.get("package",doc) if isinstance(doc,dict) else doc)
    result=analyse(packages,a.as_of);result.pop("observations")
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__":main()
