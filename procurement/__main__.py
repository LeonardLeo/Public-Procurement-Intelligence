"""Read bounded local release packages and print aggregate report."""
import argparse,json
from pathlib import Path
from .core import analyse
from .competition_export import read_local_packages
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--as-of",required=True);p.add_argument("packages",nargs="+",type=Path);a=p.parse_args()
    try:
        packages,manifest=read_local_packages(a.packages)
        result=analyse(packages,a.as_of);result.pop("observations")
        result["inputs"]=manifest
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,TypeError,KeyError,OverflowError):
        p.exit(2,"Local analysis rejected: invalid package or cutoff.\n")
if __name__=="__main__":main()
