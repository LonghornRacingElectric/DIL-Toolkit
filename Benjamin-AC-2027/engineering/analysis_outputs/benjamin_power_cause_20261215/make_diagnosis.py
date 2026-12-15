"""Create a self-contained trace viewer from the verified common time base."""

import json
import numpy as np
import pandas as pd
from diagnose import data, directed, PRIMARY, ROOT, OUT


def build():
    clk = pd.read_csv(OUT / "markers.csv").set_index("case")
    lock = pd.read_csv(OUT / "lock_traces.csv")
    audit = json.loads((OUT / "audit.json").read_text())
    events = pd.read_csv(OUT / "events.csv").set_index(["case", "simulation", "mode"])
    anchor = (
        pd.read_csv(OUT / "points.csv").query('point=="mark"').set_index(["case", "simulation", "mode"])
    )
    result = []
    for n in PRIMARY:
        end = int(round(clk.loc[n, "horizon_s"] / 0.006))
        entry = dict(id=n, mark=end, rule=clk.loc[n, "rule"], series=[])
        for who, flag in [("BobSim", "original"), ("AC", "original"), ("AC", "R"), ("AC", "A")]:
            d = directed(data(who, flag, n), n)
            grid = d.iloc[320 : 321 + end] if who == "BobSim" else d.iloc[640 : 642 + 2 * end : 2]
            assert len(grid) == end + 1 and np.allclose(grid.t_s, np.arange(end + 1) * 0.006)
            assert abs(grid.beta_out_deg.iloc[-1] - anchor.loc[(n, who, flag), "beta_out_deg"]) < 1e-6
            v = lock[(lock["case"] == n) & (lock.AC_mode == flag)]
            assert np.allclose(v.t_s, np.arange(end * 2) * 0.003)
            tor = (
                v[("bob" if who == "BobSim" else "ac") + "_interval_mean_Nm"]
                .values.reshape(-1, 2)
                .mean(axis=1)
            )
            hist = [
                np.round(grid[c].values, 5).tolist()
                for c in ["rear_N", "inside_k_pct", "dw_rps", "yaw_dps", "beta_out_deg"]
            ]
            hist.insert(3, [None] + np.round(tor, 5).tolist())
            ev = events.loc[(n, who, flag)]
            entry["series"].append(
                dict(
                    y=hist,
                    onset=round(1000 * ev.rotation_s) if ev.rotation_hit else None,
                    end=round(1000 * ev.valid_to_s),
                    limit=ev.end,
                )
            )
            entry["gas"] = np.round(grid.gas_pct, 3).tolist()
        result.append(entry)
    payload = json.dumps(
        dict(rows=result, test=audit), ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    text = (ROOT / "layout.html").read_text(encoding="utf8")
    assert text.count("@PAYLOAD@") == 1
    (ROOT / "Diagnosis.html").write_text(text.replace("@PAYLOAD@", payload), encoding="utf8")
    print("Wrote", len(result), "trace sets for", sum((d["mark"] + 1) * 4 for d in result), "observations")


if __name__ == "__main__":
    build()
