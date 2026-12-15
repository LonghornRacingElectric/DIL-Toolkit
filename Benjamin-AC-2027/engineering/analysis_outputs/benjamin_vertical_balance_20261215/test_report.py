"""Check the local chart offline, for every filter and every selectable pair."""

import pandas as pd
from playwright.sync_api import sync_playwright
from verify import ROOT, OUT, put, sha


def check():
    report = ROOT / "Load-balance.html"
    data = pd.read_csv(OUT / "paired_steady.csv")
    bad = []
    widths = [350, 390, 768, 890, 891, 1080, 1250]
    visits = {}
    with sync_playwright() as p:
        b = p.chromium.launch(
            channel="chrome", headless=True, args=["--no-first-run", "--disable-background-networking"]
        )
        t = b.new_page(viewport={"width": 1130, "height": 900}, offline=True)
        t.on("pageerror", lambda e: bad.append(str(e)))
        t.on("request", lambda r: bad.append(r.url) if not r.url.startswith("file:") else None)
        t.goto(report.as_uri())
        assert t.locator("#v").input_value() == "16" and t.locator("#h").input_value() == "18"
        for scope, d in [
            ("all", data),
            ("fit", data[data.loads_inside]),
            ("low", data[data.both_under_one_g]),
        ]:
            t.select_option("#scope", scope)
            assert t.locator("#plot circle[data-i]").count() == 2 * len(d)
            assert str(len(d)) + " turns" in t.inner_text("#recap")
            t.locator("circle[data-i]").first.evaluate(
                'e=>e.dispatchEvent(new MouseEvent("click",{bubbles:true}))'
            )
            assert t.evaluate("index") == 0
            pairs = t.evaluate("""()=>{const out=[];for(const q of rows){
              v.value=String(q.v);changeSpeed(q.h);
              const x=Array.from(document.querySelectorAll('#fields tr')).map(r=>Array.from(r.cells).slice(1).map(n=>Number(n.textContent.replace('−','-'))));
              out.push([+v.value,+h.value,x,document.getElementById('fit').textContent.startsWith('All tires')]);
            }return out}""")
            assert len(pairs) == len(d)
            for (speed, angle, values, inrange), r in zip(
                pairs, d.sort_values(["v", "h"]).itertuples(), strict=True
            ):
                assert speed == r.v and angle == r.h and inrange == r.loads_inside
                for (bob, ac), (eb, ea, places) in zip(
                    values,
                    [
                        (abs(r.lat_g_bob), abs(r.lat_g_ac), 3),
                        (r.normal_N_bob - r.rear_N_bob, r.normal_N_ac - r.rear_N_ac, 1),
                        (r.rear_N_bob, r.rear_N_ac, 1),
                        (r.normal_N_bob, r.normal_N_ac, 1),
                        (r.bob_delta_N, r.ac_delta_N, 2),
                    ],
                    strict=True,
                ):
                    assert max(abs(bob - eb), abs(ac - ea)) <= 0.5001 * 10 ** (-places), (
                        scope,
                        speed,
                        angle,
                        values,
                    )
            visits[scope] = len(pairs)
            for width in widths:
                t.set_viewport_size({"width": width, "height": 860})
                assert t.evaluate(
                    """()=>document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll("section,aside,table,.head")].every(e=>e.scrollWidth<=e.clientWidth+1)"""
                ), (width, scope)
        b.close()
    assert not bad, bad
    put(
        OUT / "browser_check.json",
        dict(
            report_sha256=sha(report),
            checked_viewport_widths=widths,
            verified_selections=visits,
            external_requests_or_errors=bad,
        ),
    )
    print("Verified all displayed table cells and tire load flags", visits)


if __name__ == "__main__":
    check()
