from pathlib import Path
import subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright,expect
out=Path("runs/screenshots");out.mkdir(parents=True,exist_ok=True)
s=subprocess.Popen([sys.executable,"-m","procurement.server"],stdout=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/") as r:
                if r.status==200:break
        except OSError:time.sleep(.2)
    with sync_playwright() as p:
        b=p.chromium.launch();page=b.new_page(viewport={"width":1440,"height":1000})
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if not r.url.startswith("http://127.0.0.1:8000/") else None)
        page.goto("http://127.0.0.1:8000/")
        expect(page.locator("#numbers")).to_contain_text("£488.71m")
        expect(page.locator("#allocation")).to_contain_text("45.35%")
        for view in ("overview","history","network","source"):
            page.locator("nav button[data-view='"+view+"']").click()
            expect(page.locator("#"+view)).to_be_visible()
            for width in (320,390,768,1440):
                page.set_viewport_size({"width":width,"height":1000})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(view,width)
                if width in (390,1440):page.screenshot(path=out/f"{view}-{width}.png",full_page=True)
        page.locator("nav button[data-view=history]").click()
        expect(page.locator("#history-numbers")).to_contain_text("19/20")
        page.locator("#category").select_option("tender")
        expect(page.locator("#history-detail")).to_contain_text("Invalid records")
        assert page.locator("#history-detail dd").last.inner_text()=="1"
        page.locator("nav button[data-view=network]").click()
        page.locator("#day").select_option("2024-06-05")
        expect(page.locator("#network-bars")).to_contain_text("13.05%")
        expect(page.locator("#network-reasons")).to_contain_text("£582,571,202.97")
        assert page.locator("#sensitivity progress").count()==3
        expect(page.locator("#merge-results")).to_contain_text("Matched award keys")
        page.locator("nav button[data-view=source]").click()
        assert page.locator("#pages .page-record").count()==4
        with page.expect_download() as dl:page.get_by_text("Download aggregate JSON").first.click()
        import json
        assert json.loads(Path(dl.value.path()).read_text())["workflow_run"]==48357802592
        assert not errors,errors
        assert not external,external
        b.close()
    print("Four research views, 16 viewport checks, history filter, aggregate download, no browser errors or external requests")
finally:s.terminate();s.wait(timeout=10)
