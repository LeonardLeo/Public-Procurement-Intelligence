"""Automated accessibility checks on local aggregate and fictional states only."""
import json
from pathlib import Path
import subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright,expect

def wait(url):
    for _ in range(100):
        try:
            with urllib.request.urlopen(url,timeout=1) as r:
                if r.status==200:return
        except OSError:time.sleep(.2)
    raise RuntimeError("Local test server unavailable")

def audit(page,axe,results,state,width):
    page.set_viewport_size({"width":width,"height":1000})
    page.add_script_tag(content=axe)
    report=page.evaluate("""async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})""")
    results.append({"state":state,"width":width,"passes":len(report["passes"]),
        "incomplete":[{"id":r["id"],"nodes":len(r["nodes"]),"targets":[n["target"] for n in r["nodes"]]} for r in report["incomplete"]],
        "violations":[{"id":r["id"],"impact":r["impact"],"targets":[n["target"] for n in r["nodes"]]} for r in report["violations"]]})

def main():
    axe=Path("node_modules/axe-core/axe.min.js").read_text()
    subprocess.run([sys.executable,"-m","scripts.review_fixture"],check=True)
    servers=[subprocess.Popen([sys.executable,"-m","procurement.server"],stdout=subprocess.DEVNULL),
             subprocess.Popen([sys.executable,"-m","procurement.review_server","runs/synthetic-review.json"],stdout=subprocess.DEVNULL)]
    results=[]
    try:
        for port in (8000,8001):wait(f"http://127.0.0.1:{port}/")
        with sync_playwright() as p:
            browser=p.chromium.launch()
            # CSP is bypassed ONLY to inject the pinned local accessibility tool.
            # The ordinary browser suite tests with production CSP intact.
            page=browser.new_page(bypass_csp=True)
            external=[]
            page.on("request",lambda req:external.append(req.url) if not req.url.startswith(("http://127.0.0.1:8000/","http://127.0.0.1:8001/")) else None)
            page.goto("http://127.0.0.1:8000/")
            expect(page.locator("#workbench")).to_be_visible()
            for view in ("overview","history","network","source","competition"):
                page.locator(f"nav button[data-view={view}]").click()
                for width in (390,1440):audit(page,axe,results,view,width)
            page.locator("#competition-demo-toggle").click()
            expect(page.locator("#competition-demo")).to_be_visible()
            for width in (390,1440):audit(page,axe,results,"fictional-competition",width)
            page.locator("nav button[data-view=history]").click()
            page.locator("#lifecycle-toggle").click()
            expect(page.locator("#lifecycle-demo")).to_be_visible()
            for width in (390,1440):audit(page,axe,results,"fictional-lifecycle",width)
            page.goto("http://127.0.0.1:8001/")
            expect(page.locator("#ready")).to_be_visible()
            for width in (390,1440):audit(page,axe,results,"review-queue",width)
            page.locator(".queue-entry").first.click()
            for width in (390,1440):audit(page,axe,results,"review-selection",width)
            page.locator("#query").fill("no matching award")
            expect(page.locator("#detail")).to_be_hidden()
            for width in (390,1440):audit(page,axe,results,"review-empty",width)
            assert not external,external
            browser.close()
    finally:
        for server in servers:server.terminate();server.wait(timeout=10)
    out=Path("runs/accessibility.json");out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"axe_core":"4.10.3","scope":"Automated WCAG 2.0/2.1 A/AA rule checks; not a full accessibility audit or certification.","checks":results},indent=2)+"\n")
    failures=[r for r in results if r["violations"]]
    print(f"Accessibility: {len(results)} state/viewport checks; {len(failures)} with violations; {sum(len(r['incomplete']) for r in results)} manual-review rule results")
    for r in failures:print(r["state"],r["width"],r["violations"])
    for r in results:
        if r["incomplete"]:print("Manual review:",r["state"],r["width"],r["incomplete"])
    assert not failures,"Automated accessibility violations"

if __name__=="__main__":main()
