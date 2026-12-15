"""Exercise controls and render the offline report in an isolated headless browser."""

from pathlib import Path
import os, sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = (
    (Path(sys.argv[1]) if len(sys.argv) > 1 else root / "docs/Validation.html")
    .resolve()
    .as_uri()
)
out = Path(os.environ["BB_TMP"])
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome",
        headless=True,
        args=["--disable-background-networking", "--no-first-run"],
    )
    page = browser.new_page(viewport={"width": 1320, "height": 1070})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("https://**/*", lambda route: route.abort())
    page.goto(url)
    page.wait_for_timeout(500)
    assert page.locator("img").evaluate("img=>img.complete && img.naturalWidth>0")
    page.wait_for_function(
        'Math.abs(document.querySelector("audio").duration-12.5)<.01', timeout=6000
    )
    page.screenshot(path=out / "report-desktop.png")
    assert not errors, errors
    cases = page.locator("#case option").evaluate_all("(els)=>els.map(e=>e.value)")
    assert len(cases) == 22, cases
    page.evaluate("window.scrollTo(0,575)")
    page.screenshot(path=out / "report-trace.png")
    page.evaluate("window.scrollTo(0,0)")
    for name in cases:
        page.select_option("#case", name)
        assert "undefined" not in page.locator("#note").inner_text()
        assert len(page.locator("#wheels tr").all()) == 4
        assert page.locator("#curve").evaluate("c=>c.width>600")
    page.select_option("#case", "lane_accel")
    assert "independently" in page.locator("#note").inner_text()
    page.select_option("#signal", "RR_omega")
    page.select_option("#case", "accel")
    if page.locator("#setup option").count() > 1:
        for opt in ["raw", "mirror", "x"]:
            page.select_option("#setup", opt)
    assert "-3.55 m" in page.locator("#note").inner_text()
    page.select_option("#ref", "original")
    assert "-2.72 m" in page.locator("#note").inner_text()
    page.select_option("#ref", "direct")
    page.select_option("#signal", "RL_kappa")
    page.locator("#tick").focus()
    page.keyboard.press("End")
    assert page.locator("#stamp").inner_text().startswith("4.86")
    page.locator('[data-target="steady"]').click()
    for group in ["simple", "sensitivity", "off"]:
        page.select_option("#turnType", group)
        assert page.locator("#turnRows tr").count() == 20
    page.select_option("#turnType", "circle")
    assert page.locator("#turnRows tr").count() == 31
    page.select_option("#coverage", "outside")
    assert page.locator("#turnRows tr").count() >= 5
    page.locator('[data-target="r20"]').click()
    assert page.locator("#contact tr").count() == 4
    assert "56,383" in page.locator("#contact").inner_text()
    assert "0.0701" in page.locator("#contact").inner_text()
    page.select_option("#axis", "fx")
    page.select_option("#fz", "222")
    page.select_option("#gamma", "4")
    page.screenshot(path=out / "report-tire.png")
    assert "121" in page.locator("#tireValues").inner_text()
    page.select_option("#axis", "mz")
    assert "97" in page.locator("#tireValues").inner_text()
    for axis in ["cx", "cy", "cm"]:
        page.select_option("#axis", axis)
        for theta in ["-12", "-6", "-3", "3", "6", "12"]:
            page.select_option("#theta", theta)
            assert page.locator("#sample").get_attribute("max") == "6"
            assert "NaN" not in page.locator("#tireValues").inner_text()
    page.locator('[data-target="edge"]').click()
    assert page.locator("#edgeRows tr").count() == 13
    assert page.locator("#precision tr").count() == 4
    assert "-3.5455" in page.locator("#precision").inner_text()
    page.locator('[data-target="method"]').click()
    assert "undefined" not in page.locator("#method").inner_text()
    page.locator('[data-target="history"]').click()
    page.set_viewport_size({"width": 390, "height": 980})
    page.select_option("#case", "slalom")
    page.wait_for_timeout(100)
    page.screenshot(path=out / "report-mobile.png")
    for tab in ["steady", "history", "edge", "method", "r20"]:
        page.locator(f'[data-target="{tab}"]').click()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2"), tab
    assert not errors, errors
    print(
        "Desktop + mobile offline report passed",
        len(cases),
        "maneuvers. No script errors.",
    )
    browser.close()
