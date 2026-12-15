"""Offline Chromium checks for every embedded run, data export, charts and responsive layout."""

import json, hashlib, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import pandas as pd

HERE = Path(__file__).resolve().parent


def test(preview=False):
    link = (HERE / ("preview.html" if preview else "Report.html")).as_uri()
    problems = []
    requests = []
    evidence = Path(os.environ.get("BB_TMP", str(HERE / "checks"))) / "ui"
    evidence.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="chrome", headless=True, args=["--disable-background-networking", "--no-first-run"]
        )
        p = browser.new_page(viewport={"width": 1360, "height": 1030}, accept_downloads=True)
        p.on("pageerror", lambda exc: problems.append(str(exc)))

        def block(route):
            requests.append(route.request.url[:100])
            route.abort()

        p.route("https://**/*", block)
        p.route("http://**/*", block)
        p.set_default_timeout(8000)
        p.goto(link)
        p.wait_for_function("document.documentElement.dataset.ready==='yes'")
        p.wait_for_timeout(100)

        def snapshot(k):
            p.screenshot(path=evidence / (k + ".png"))

        def chart_check(expect):
            q = p.evaluate("""()=>{
              const a=Array.from(document.querySelectorAll("section:not([hidden]) .chart svg"));
              return [a.length,a.some(w=>/NaN|Infinity|undefined/.test(w.outerHTML)),a.some(w=>w.width.baseVal.value>1+w.parentElement.clientWidth),
                /NaN|undefined/.test(document.querySelector('section:not([hidden])').innerText)]
              }""")
            if not preview:
                assert q[0] == expect, q
            assert not any(q[1:]), q

        def nav(id):
            p.locator('nav [href="#' + id + '"]').click()
            p.locator("#" + id).wait_for(state="visible")

        snapshot("steady")
        chart_check(3)
        for v in ["10 m/s", "16 m/s", "22 m/s"]:
            p.locator("#speed").get_by_text(v, exact=True).click()
            for side in ["Left", "Right"]:
                p.locator("#turn").get_by_text(side, exact=True).click()
                p.locator("#station").press("End")
                p.locator("#station").press("Home")
                p.locator("#zoom").click()
                p.locator("#relative").click()
                p.locator("#radius").get_by_text(
                    "20 m" if side == "Left" else "9.125 m", exact=True
                ).click()
                chart_check(3)
        nav("power")
        snapshot("power")
        for side in ["Left", "Right"]:
            p.locator("#pturn").get_by_text(side, exact=True).click()
            for n in p.locator("#pedal option").evaluate_all("o=>o.map(e=>e.value)"):
                p.select_option("#pedal", n)
                chart_check(2)
            p.locator("#pTime").press("Home")
            p.locator("#pTime").press("End")
            for level in ["3", "5", "7"]:
                p.select_option("#warningLevel", level)
                assert "at " + level + "°" in p.locator("#pickupRows").inner_text()
            p.select_option("#pedal", "drive36_L" if side == "Left" else "drive32_R")
            p.locator("#momentDetail summary").click()
            assert ("−23.60" if side == "Left" else "−27.48") in p.locator("#momentTable").inner_text()
            if side == "Right":
                assert "162 ms" in p.locator("#delayNote").inner_text()
            p.locator("#momentDetail summary").click()
        p.select_option("#pedal", "drive32_R")
        p.locator("#openRun").click()
        p.wait_for_function(
            "document.getElementById('test').value==='drive32_R' && !document.getElementById('csv').disabled"
        )
        assert p.input_value("#test") == "drive32_R"
        snapshot("exit-run")
        p.locator("#full").check()
        p.locator("#time").press("End")
        assert p.locator("#traceFlag").get_attribute("data-state") == "cut"
        p.locator("#full").uncheck()
        groups = p.locator("#channels option").evaluate_all("o=>o.map(e=>e.value)")
        for g in groups:
            p.select_option("#channels", g)
            for choice in [True, False]:
                p.locator("#delta").set_checked(choice)
                chart_check(7)
        p.select_option("#channels", "Body motion")
        cases = p.locator("#test option").evaluate_all("o=>o.map(e=>e.value)")
        assert len(cases) == len(set(cases)) == len(pd.read_csv(HERE / "results/errors.csv"))
        # Decode each embedded payload in-browser. Match the complete downloaded CSV byte for byte.
        for i, name in enumerate(cases):
            p.select_option("#test", name)
            p.wait_for_function(
                "!document.getElementById('csv').disabled && !document.getElementById('traceName').innerText.startsWith('Reading')"
            )
            chart_check(7)
            with p.expect_download() as info:
                p.locator("#csv").click()
            bundle = info.value
            assert bundle.suggested_filename == name + ".csv"
            src = HERE / "telemetry" / (name + ".csv")
            assert bundle.path().read_bytes() == src.read_bytes(), name
            bundle.delete()
            if name == "slalom":
                snapshot("slalom")
                p.locator("#time").press("Home")
                p.locator("#play").click()
                p.wait_for_function("Number(document.getElementById('time').value)>1")
                p.locator("#play").click()
                assert float(p.input_value("#time")) > 1
            if name == "long30_L":
                p.locator("#time").press("End")
                p.evaluate("document.getElementById('pathPlot').scrollIntoView({block:'center'})")
                assert "3.222" in p.locator("#offsetRead").inner_text()
                snapshot("paths")
        nav("checks")
        snapshot("checks")
        chart_check(0)
        for width in [1024, 820, 768, 420, 375, 320]:
            p.set_viewport_size({"width": width, "height": 970})
            p.wait_for_timeout(180)
            for name, ncharts in [("power", 2), ("balance", 3), ("traces", 7), ("checks", 0)]:
                nav(name)
                if name == "traces":
                    p.wait_for_function("!document.getElementById('csv').disabled")
                p.wait_for_timeout(100)
                assert p.evaluate("document.body.scrollWidth<=window.innerWidth")
                chart_check(ncharts)
                if width == 375:
                    snapshot(name + "-phone")
        assert not problems and not requests, (problems, requests)
        print(
            "PASS offline Chromium",
            browser.version,
            "All",
            len(cases),
            "CSV exports match. Presets",
            len(groups),
            "Layouts",
            7,
            "External requests",
            len(requests),
        )
        if not preview:
            (HERE / "results/ui_test.json").write_text(
                json.dumps(
                    dict(
                        report_sha256=hashlib.sha256((HERE / "Report.html").read_bytes()).hexdigest(),
                        browser=browser.version,
                        verified_downloads=len(cases),
                        channel_groups=len(groups),
                        verified_widths=[1360, 1024, 820, 768, 420, 375, 320],
                        script_errors=problems,
                        external_requests=requests,
                    ),
                    indent=2,
                )
                + "\n"
            )
        browser.close()


if __name__ == "__main__":
    test("--preview" in sys.argv)
