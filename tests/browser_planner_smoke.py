"""Optional off-network QA with Playwright and a local Chromium installation.

Example: CHROMIUM=/usr/bin/chromium python tests/browser_planner_smoke.py
The browser is not needed to run the statistical tests or use the HTML offline.
"""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

WEB=Path(__file__).resolve().parents[1]/"web"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM"),headless=True,args=["--no-sandbox"])
    for w,h in [(1280,850),(390,844)]:
        ctx=browser.new_context(viewport={"width":w,"height":h},offline=True)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda x:errors.append(str(x)))
        page.goto((WEB/"index.html").as_uri())
        assert "A lift in orders" in page.locator("h1").inner_text()
        page.get_by_role("link",name="Open the design planner").click()
        assert page.locator("#joint").inner_text()=="33.64%"
        assert "480 pairs" in page.locator("#recommendation").inner_text()
        page.locator("#pairs").select_option("480")
        assert page.locator("#joint").inner_text()=="86.18%"
        page.locator("#setting").select_option("stress")
        page.locator("#pairs").select_option("640")
        assert page.locator("#joint").inner_text()=="68.52%"
        assert "None" in page.locator("#recommendation").inner_text()
        page.locator("#setting").select_option("reference")
        page.locator("#harm").select_option("0.35")
        assert page.locator("#joint").inner_text()=="2.34%"
        assert "False clearance" in page.locator("#interpretation").inner_text()
        page.locator("#harm").select_option("0.5")
        assert page.locator("#joint").inner_text()=="0.00%"
        page.locator("#conversion").select_option("0.0")
        page.locator("summary").click()
        assert page.locator("#datatable tr").count()==7
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.get_by_role("link",name="Inspect the original trial").click()
        assert "+2.23 pp" in page.locator("#effect").inner_text()
        page.locator("#metric").select_option("late_orders")
        assert "+0.39 pp" in page.locator("#effect").inner_text()
        page.locator("#wash").select_option("60")
        page.locator("#group").select_option("Tight")
        assert "80 randomized pairs" in page.locator("#note").inner_text()
        assert not errors,errors
        ctx.close()
        print(f"PASS: {w}x{h}, offline navigation, four planner selectors, false clearance, old trial filters, no overflow or page errors.")
    browser.close()

