from pathlib import Path
import subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright,expect
subprocess.run([sys.executable,"-m","scripts.review_fixture"],check=True)
s=subprocess.Popen([sys.executable,"-m","procurement.review_server","runs/synthetic-review.json"],stdout=subprocess.DEVNULL)
try:
    for _ in range(80):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8001/") as r:
                if r.status==200:break
        except OSError:time.sleep(.2)
    with sync_playwright() as pw:
        b=pw.chromium.launch();p=b.new_page(viewport={"width":1440,"height":900})
        errors=[];external=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("request",lambda r:external.append(r.url) if not r.url.startswith("http://127.0.0.1:8001/") else None)
        p.goto("http://127.0.0.1:8001/")
        expect(p.locator("#ledger-kind")).to_contain_text("FICTIONAL FIXTURE")
        expect(p.locator("#result-count")).to_have_text("45 matching observations")
        assert p.locator(".queue-entry").count()==20
        p.locator("#next").click();expect(p.locator("#page")).to_have_text("2 / 3")
        p.locator("#query").fill("fixture-award-004")
        expect(p.locator("#result-count")).to_have_text("1 matching observations")
        p.locator(".queue-entry").click();expect(p.locator("#award")).to_contain_text("GBP 1400")
        assert p.locator("#history .history-row").count()==2
        expect(p.locator("#flags")).to_contain_text("Multiple supplier entries")
        p.locator("#reason").select_option("none");expect(p.locator("#result-count")).to_have_text("0 matching observations")
        expect(p.locator("#detail")).to_be_hidden()
        p.locator("#reason").select_option("all");p.locator("#currency").select_option("GBP")
        p.locator(".queue-entry").click()
        out=Path("runs/review-captures");out.mkdir(parents=True,exist_ok=True)
        for w in (320,390,768,1440):
            p.set_viewport_size({"width":w,"height":900})
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if w in (390,1440):p.screenshot(path=out/f"synthetic-review-{w}.png",full_page=True)
        assert not errors,errors
        assert not external,external
        b.close()
    print("Synthetic review: pagination, query, reason/currency filters, history, four widths, no external requests")
finally:s.terminate();s.wait(timeout=10)
