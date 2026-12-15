"""Headless offline checks on each view, all clocks and both compact and wide layouts."""

from verify_power import ROOT, OUT, sha, put, csv
from cases import PRIMARY
from playwright.sync_api import sync_playwright
import numpy as np

f = ROOT / "Diagnosis.html"
z = csv("points")
v = z[(z.point == "mark") & (z.ok == 1)].set_index(["case", "simulation", "mode"])
errs = []
external = []
tested = 0
with sync_playwright() as p:
    b = p.chromium.launch(
        channel="chrome", headless=True, args=["--no-first-run", "--disable-background-networking"]
    )
    t = b.new_page(viewport={"width": 1230, "height": 990})
    t.on("pageerror", lambda e: errs.append(str(e)))
    t.on("request", lambda r: external.append(r.url) if not r.url.startswith("file:") else None)
    t.goto(f.as_uri())
    assert t.locator("svg").count() == 6
    for i, name in enumerate(PRIMARY):
        t.select_option("#case", str(i))
        for mode in ["0", "2", "3"]:
            t.select_option("#mode", mode)
            assert t.evaluate("selected.id") == name
            keys = [("BobSim", "original"), ("AC", "original")]
            if mode != "0":
                keys.append(("AC", "R" if mode == "2" else "A"))
            assert t.locator("svg path").count() == len(keys) * 6
            assert not t.locator("svg [d*=NaN]").count()
            values = t.evaluate(
                "Array.from(document.querySelectorAll('.values'),g=>Array.from(g.children,s=>Number(s.textContent.replace('−','-'))))"
            )
            for j, key in enumerate(keys):
                row = v.loc[(name, *key)]
                for k, field, eps in [
                    (0, "rear_N", 0.5),
                    (1, "inside_k_pct", 0.005),
                    (2, "dw_rps", 0.005),
                    (4, "yaw_dps", 0.05),
                    (5, "beta_out_deg", 0.005),
                ]:
                    assert abs(row[field] - values[k][j]) < eps + 1e-5, (name, k, j)
                assert np.isfinite(values[3][j])
            t.locator("#ramp").evaluate("b=>b.click()")
            assert "+0.360 s" in t.inner_text("#current") and t.evaluate("idx") == 60
            t.locator("#mark").evaluate("b=>b.click()")
            assert t.evaluate("idx===selected.mark")
            tested += 1
    for width in (340, 390, 670, 768, 920, 1050, 1230):
        t.set_viewport_size({"width": width, "height": 910})
        assert t.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
    t.locator("svg").first.click(position={"x": 140, "y": 65})
    assert t.evaluate("idx>0 && idx<selected.mark")
    t.locator("summary").click()
    assert t.locator("details").evaluate("e=>e.open")
    assert not errs and not external, (errs, external)
    b.close()
put(
    OUT / "browser_check.json",
    dict(
        view_combinations=tested,
        viewport_widths=[340, 390, 670, 768, 920, 1050, 1230],
        no_script_errors=True,
        no_network_requests=True,
        report_sha256=sha(f),
    ),
)
print("Verified", tested, "selections, time controls, endpoints, and seven viewport widths")
