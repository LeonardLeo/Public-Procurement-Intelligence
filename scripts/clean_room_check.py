"""Execute both read-only local viewers in a stdlib-only temporary venv."""
import json,os,subprocess,sys,tempfile,venv
from pathlib import Path

def main():
    root=Path("runs");root.mkdir(exist_ok=True)
    # No pip setup, optional libraries, network, or global interpreter packages.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        venv.EnvBuilder(with_pip=False,system_site_packages=False).create(tmp)
        python=Path(tmp)/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")}
        code="""
import importlib.util,json,threading,http.client,tempfile
from pathlib import Path
from procurement.server import make_server
from procurement.review_server import make_review_server
from procurement.local_review import build_ledger
from procurement.competition_demo import fixture,CUTOFF
if importlib.util.find_spec('jsonschema') is not None:raise RuntimeError('Unexpected global dependency')
with tempfile.TemporaryDirectory(dir='runs') as temp:
    p=Path(temp)/'fixture.json';p.write_text(json.dumps(build_ledger(fixture(),CUTOFF)))
    servers=[make_server(0),make_review_server(p,0)]
    threads=[threading.Thread(target=s.serve_forever,daemon=True) for s in servers]
    for t in threads:t.start()
    count=0
    try:
        for s,paths in zip(servers,[('/', '/api/initial','/scottish','/api/scottish-summary'),('/','/api/ledger')]):
            for path in paths:
                c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=5)
                try:
                    c.request('GET',path);r=c.getresponse()
                    if r.status!=200 or not r.read():raise RuntimeError('Failed local route '+path)
                    count+=1
                finally:c.close()
    finally:
        for s,t in zip(servers,threads):s.shutdown();s.server_close();t.join()
    print(json.dumps({'stdlib_only':True,'routes_passed':count,'network_acquisition':False}))
"""
        report=json.loads(subprocess.check_output([str(python.resolve()),"-s","-c",code],env=env,text=True,timeout=30))
    (root/"clean-room.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Clean environment:",report)
if __name__=="__main__":main()
