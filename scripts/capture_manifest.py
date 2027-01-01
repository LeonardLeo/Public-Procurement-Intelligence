from pathlib import Path
import hashlib,json,os,struct,shutil
dst=Path("docs/screenshots");dst.mkdir(parents=True,exist_ok=True)
records=[]
for view in ("overview","history","network","source","competition","competition-demo","lifecycle-demo","scottish"):
    for w in (390,1440):
        name=f"{view}-{w}.png";p=Path("runs/screenshots")/name;data=p.read_bytes()
        assert data[:8]==b"\x89PNG\r\n\x1a\n"
        width,height=struct.unpack(">II",data[16:24]);assert width==w
        shutil.copyfile(p,dst/name);records.append({"file":name,"sha256":hashlib.sha256(data).hexdigest(),"width":width,"height":height,"mode":"separate Scottish historical aggregate" if view=="scottish" else "fictional lifecycle demonstration" if view=="lifecycle-demo" else "fictional competition demonstration" if view=="competition-demo" else "frozen field presence; detailed competition unavailable" if view=="competition" else "frozen historical aggregate viewer"})
for w in (390,1440):
    name=f"synthetic-review-{w}.png";p=Path("runs/review-captures")/name;data=p.read_bytes()
    assert data[:8]==b"\x89PNG\r\n\x1a\n"
    width,height=struct.unpack(">II",data[16:24]);assert width==w
    shutil.copyfile(p,dst/name);records.append({"file":name,"sha256":hashlib.sha256(data).hexdigest(),"width":width,"height":height,"mode":"synthetic local evidence"})
(dst/"manifest.json").write_text(json.dumps({"source_commit":os.environ["GITHUB_SHA"],"workflow_run":os.environ["GITHUB_RUN_ID"],"mode":"verified historical aggregates, separate Scottish study, field presence with unavailable detailed competition, and explicitly synthetic demonstrations","captures":records},indent=2)+"\n")
