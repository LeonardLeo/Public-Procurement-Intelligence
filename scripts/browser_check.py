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
        page.keyboard.press("Tab")
        expect(page.locator(".skip")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("#main")).to_be_focused()
        nav=page.locator("nav button[data-view=history]")
        nav.focus();page.keyboard.press("Enter")
        expect(page.locator("#history")).to_be_visible()
        expect(page.locator("#view-announcement")).to_contain_text("Record histories")
        for view in ("overview","history","network","source","competition"):
            page.locator("nav button[data-view='"+view+"']").click()
            expect(page.locator("#"+view)).to_be_visible()
            for width in (320,390,768,1440):
                page.set_viewport_size({"width":width,"height":1000})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(view,width)
                if width in (390,1440):page.screenshot(path=out/f"{view}-{width}.png",full_page=True)
        page.locator("nav button[data-view=competition]").click()
        expect(page.locator("#competition-demo")).to_be_hidden()
        expect(page.locator("#competition-status")).to_contain_text("unavailable")
        assert page.locator("#historical-presence tr").count()==3
        for i,expected in enumerate(("338 / 338","274 / 274","361 / 361")):
            expect(page.locator("#historical-presence tr").nth(i)).to_contain_text(expected)
        expect(page.locator("#historical-presence-note")).to_contain_text("not evidence")
        page.locator("#competition-demo-toggle").click()
        expect(page.locator("#competition-demo")).to_be_visible()
        expect(page.locator("#competition-demo .fiction-band")).to_contain_text("FICTIONAL DATA")
        expect(page.locator("#competition-numbers")).to_contain_text("37.5%")
        page.locator("#competition-currency").select_option("GBP")
        expect(page.locator("#competition-currency-totals")).to_contain_text("GBP 700")
        expect(page.locator("#competition-currency-totals")).to_contain_text("GBP 400")
        expect(page.locator("#competition-methods")).to_contain_text("Not available")
        page.locator("#competition-currency").select_option("EUR")
        expect(page.locator("#competition-currency-totals")).to_contain_text("EUR 50")
        assert page.locator("#competition-awards tr").count()==1
        expect(page.locator("#competition-awards")).not_to_contain_text("GBP")
        page.locator("#competition-currency").select_option("GBP")
        for width in (320,390,768,1440):
            page.set_viewport_size({"width":width,"height":1000})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("competition-demo",width)
            if width in (390,1440):page.screenshot(path=out/f"competition-demo-{width}.png",full_page=True)
        page.set_viewport_size({"width":390,"height":1000})
        expect(page.locator("#competition-demo .table-scroll-hint").first).to_be_visible()
        region=page.get_by_role("region",name="Tender reporting table")
        assert region.evaluate("(e)=>e.scrollWidth>e.clientWidth")
        region.focus()
        page.keyboard.press("ArrowRight")
        # Poll the read-only scroll position; do not relax CSP or set scrollLeft.
        for _ in range(60):
            if region.evaluate("(e)=>e.scrollLeft")>0:break
            time.sleep(.05)
        else:raise AssertionError("Native keyboard scrolling did not move the table")
        expect(page.locator("#competition-methods-note")).to_be_visible()
        page.locator("#competition-demo-toggle").click()
        expect(page.locator("#competition-demo")).to_be_hidden()
        expect(page.locator("#competition-demo-toggle")).to_have_attribute("aria-expanded","false")
        page.locator("nav button[data-view=history]").click()
        expect(page.locator("#history-numbers")).to_contain_text("19/20")
        page.locator("#category").select_option("tender")
        expect(page.locator("#history-detail")).to_contain_text("Invalid records")
        assert page.locator("#history-detail dd").last.inner_text()=="1"
        expect(page.locator("#lifecycle-demo")).to_be_hidden()
        page.locator("#lifecycle-toggle").click()
        expect(page.locator("#lifecycle-demo")).to_be_visible()
        expect(page.locator("#lifecycle-demo .fiction-band")).to_contain_text("FICTIONAL DATA")
        expect(page.locator("#lifecycle-summary")).to_contain_text("1 ambiguous timestamp groups")
        page.locator("#lifecycle-kind").select_option("contract")
        expect(page.locator("#lifecycle-status")).to_contain_text("terminated")
        expect(page.locator("#lifecycle-links")).to_contain_text("not observed by release")
        expect(page.locator("#lifecycle-changes")).to_contain_text("newly present")
        for width in (320,390,768,1440):
            page.set_viewport_size({"width":width,"height":1000})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("lifecycle-demo",width)
            if width in (390,1440):page.screenshot(path=out/f"lifecycle-demo-{width}.png",full_page=True)
        page.locator("#lifecycle-toggle").click()
        expect(page.locator("#lifecycle-demo")).to_be_hidden()
        page.locator("nav button[data-view=network]").click()
        page.locator("#day").select_option("2024-06-05")
        expect(page.locator("#network-bars")).to_contain_text("13.05%")
        expect(page.locator("#network-reasons")).to_contain_text("£582,571,202.97")
        expect(page.locator("#identity-recovered-rows")).to_contain_text("£366,040,000.00")
        assert page.locator("#identity-recovered-rows tr").count()==6
        page.locator("#day").select_option("2024-06-03")
        expect(page.locator("#identity-recovered-rows")).to_contain_text("£209,283,831.88")
        expect(page.locator("#identity-recovered-rows")).not_to_contain_text("£366,040,000.00")
        page.locator("#day").select_option("2024-06-05")
        assert page.locator("#sensitivity progress").count()==3
        expect(page.locator("#merge-results")).to_contain_text("Matched award keys")
        page.locator("nav button[data-view=source]").click()
        assert page.locator("#pages .page-record").count()==4
        expect(page.locator("#runs")).to_contain_text("Recovered identity diagnostics")
        with page.expect_download() as dl:page.get_by_text("Download aggregate JSON").first.click()
        import json
        assert json.loads(Path(dl.value.path()).read_text())["workflow_run"]==48357802592
        page.locator("nav button[data-view=competition]").click()
        page.get_by_role("link",name="Explore the separate Scottish historical study").click()
        expect(page.locator("#scotland-study")).to_be_visible()
        expect(page.locator("#scotland-values")).to_contain_text("6,344,802,661.64")
        expect(page.locator("#scotland-bids")).to_contain_text("210")
        page.locator("#scotland-year").select_option("2025")
        expect(page.locator("#scotland-values")).to_contain_text("7,620,371,482.93")
        expect(page.locator("#scotland-values")).to_contain_text("USN")
        page.locator("#scotland-population").select_option("candidate")
        expect(page.locator("#scotland-values")).to_contain_text("14,766,342.74")
        expect(page.locator("#scotland-values")).not_to_contain_text("USN")
        expect(page.locator("#scotland-bids")).to_contain_text("9")
        expect(page.locator("#scotland-cohort")).to_contain_text("30.93% (30/97)")
        expect(page.locator("#scotland-comparison")).to_contain_text("23.08% (9/39)")
        expect(page.locator("#scotland-comparison")).to_contain_text("63.33% (19/30)")
        # Native keyboard interaction, not a programmatically dispatched change.
        page.locator("#scotland-population").focus()
        page.keyboard.press("ArrowUp")
        expect(page.locator("#scotland-comparison")).to_contain_text("22.26% (205/921)")
        expect(page.locator("#scotland-comparison")).to_contain_text("89.67% (486/542)")
        expect(page.locator("#scotland-selection")).to_contain_text("All supplied")
        for width in (320,390,768,1440):
            page.set_viewport_size({"width":width,"height":1000})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),("scottish",width)
            # Native selects can clip choice labels even when the page has no overflow.
            readable=page.locator("#scotland-population").evaluate("""el=>{
                const style=getComputedStyle(el),ctx=document.createElement("canvas").getContext("2d");
                ctx.font=style.fontWeight+" "+style.fontSize+" "+style.fontFamily;
                const available=el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)-30;
                return [...el.options].every(o=>ctx.measureText(o.textContent).width<=available);
            }""")
            assert readable,("Scottish population option clipped",width)
            if width in (390,1440):page.screenshot(path=out/f"scottish-{width}.png",full_page=True)
        with page.expect_download() as dl:page.get_by_role("link",name="Download aggregate JSON").click()
        downloaded=json.loads(Path(dl.value.path()).read_text())
        assert downloaded["source_coverage_verified"] is False
        assert downloaded["cohorts"]["2025"]["last_fully_observable_january_day_utc"]=="2025-01-30"
        page.get_by_role("link",name="Return to Contracts Finder research").click()
        expect(page.locator("#workbench")).to_be_visible()
        page.get_by_role("link",name="Scottish study").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#scotland-study")).to_be_visible()
        assert not errors,errors
        assert not external,external
        b.close()
    print("Five research views plus Scottish study and two fictional states, 32 viewport checks, lifecycle object filter, mobile table scrolling, currency filtering, history filter, aggregate download, no browser errors or external requests")
finally:s.terminate();s.wait(timeout=10)
