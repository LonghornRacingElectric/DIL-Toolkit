"""Numerical controls. The mirror tests reflect the FR/RR tire axes in a separate process only."""

import concurrent.futures as cf
import contextlib, io, sys
from pathlib import Path
import numpy as np
import pandas as pd
import maneuvers as m
import reference as r
from experiment import plan, input_at, SYMM, BASE, STOPPED
from scipy.integrate import solve_ivp
from transients import complete

ROOT = Path("/balance/bob")
ORIGINAL = r.MF


class Mirrored:
    def evaluate(self, f, a, k, g, v):
        s = np.array([1.0, -1.0, 1.0, -1.0])
        x, y, mx, my, mz = ORIGINAL.evaluate(f, a * s, k, g * s, v)
        return x, y * s, mx * s, my, mz * s


def independent_stop(fun, span, initial, **kwargs):
    def event(t, z):
        return np.tan(np.deg2rad(10)) * z[14] - abs(z[15])

    event.direction = -1
    event.terminal = True
    assert kwargs["method"] == "DOP853"
    return solve_ivp(fun, span, initial, **{**kwargs, "events": event})


def run(job):
    kind, name = job
    assert kind in ("mirror", "independent", "kin")
    folder = ROOT / kind
    folder.mkdir(exist_ok=True)
    r.MF = Mirrored() if kind == "mirror" else ORIGINAL
    try:
        if name.startswith("trim"):
            side = 1 if name.endswith("L") else -1
            out = folder / (name + ".csv")
            if out.exists():
                return str(out)
            rows = []
            model = r.create(51 if kind == "kin" else 41)
            seed = None
            for h in range(50):
                row, seed, _ = r.solve_steady(model, 16, side * h, seed=seed)
                assert row["residual"] < 1e-6
                row["side"] = side
                rows.append(row)
            q = pd.DataFrame(rows)
            q.to_csv(out, index=False, float_format="%.12g")
            peak = q.loc[abs(q.lat_g).idxmax()]
            return [name, round(peak.lat_g, 5), peak.hand_deg]
        else:
            m.SRC = folder
            m.SCENES[name] = plan(name)
            m.command = input_at
            rk = kind == "independent"
            m.solve_ivp = independent_stop if rk and name in STOPPED else solve_ivp
            out = folder / "maneuvers" / (name + "_transient_fine" + ("_rk" if rk else "") + ".csv")
            if not out.exists():
                with contextlib.redirect_stdout(io.StringIO()):
                    m.trial(name, True, check=True, explicit=rk)
            data = pd.read_csv(out)
            assert np.isfinite(data.values).all()
            assert complete(name, data)
            assert np.allclose(
                data[["gas", "brake", "hand_deg"]].values,
                [input_at(name, t) for t in data.time_s],
                rtol=1.0e-7,
                atol=1.0e-7,
            )
            return [kind, name, round(data.lat_g.abs().max(), 4), round(data.beta_deg.abs().max(), 3)]
    finally:
        r.MF = ORIGINAL


if __name__ == "__main__":
    jobs = []
    for kind in sys.argv[1:] or ["mirror", "kin", "independent"]:
        if kind == "mirror":
            names = ["trim_L", "trim_R"] + SYMM
        elif kind == "kin":
            names = ["trim_L", "trim_R"]
        elif kind == "independent":
            names = BASE + [
                "coast",
                "rolling",
                "drive32.5_L",
                "drive28.5_R",
                "edgebrake_R",
                "drive32.25_L",
                "drive28.25_R",
                "drive37.5_L",
                "drive29.75_R",
                "pulse090_L",
                "pulse108_R",
                "drive36_L",
                "drive32_R",
            ]
        elif kind.startswith("case="):
            names = kind[5:].split(",")
            kind = "independent"
        else:
            raise ValueError(kind)
        jobs.extend((kind, t) for t in names)
    with cf.ProcessPoolExecutor(max_workers=6) as pool:
        for f in cf.as_completed(pool.submit(run, job) for job in jobs):
            print(f.result(), flush=True)
