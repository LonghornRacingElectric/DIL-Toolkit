"""Non-baseline sensitivity. Cancel only body-lateral tire force contribution to world heave acceleration.
This is a counterfactual intervention, not a physical model, tire fit or DIL calibration.
"""

from pathlib import Path
import io, contextlib
import concurrent.futures as cf
import numpy as np
import pandas as pd
import reference as r
import maneuvers as m
from experiment import plan, input_at
from transients import stop_deep_spin, complete

ROOT = Path("/balance/bob/projection")


class NoLateralSupport(r.Reference):
    def solve(self, state, *args, **kwargs):
        q, o = super().solve(state, *args, **kwargs)
        # Body-y tire force contributes R_zy*sum(F_y)/m to inertial Z acceleration.
        # Offset that contribution through body-z acceleration alone.
        R = r._body_to_world_rotation(state[3:6])
        assert R[2, 2] > 0.9
        q[2] -= (R[2, 1] / R[2, 2]) * sum(o.wheel_forces_body_n[:, 1]) / self.parameters.mass_kg
        return q, o


def create(n):
    return NoLateralSupport(r.create(n).parameters)


def job(name):
    m.SRC = ROOT
    m.create = create
    model = create(41)
    if name.startswith("trim"):
        v, sgn = map(int, name.split("_")[1:])
        rows = []
        seed = None
        for h in range({10: 75, 16: 50, 22: 39}[v]):
            row, seed, _ = r.solve_steady(model, v, h * sgn, seed=seed)
            assert row["residual"] < 1.0e-6
            row.update(side=sgn)
            rows.append(row)
        t = pd.DataFrame(rows)
        t.to_csv(ROOT / (name + ".csv"), index=False, float_format="%.11g")
        p = t.loc[t.lat_g.abs().idxmax()]
        return [name, p.hand_deg, round(p.lat_g, 5), round(p.filter(like="Fz_N").sum(), 3)]
    m.SCENES[name] = plan(name)
    m.command = input_at
    m.solve_ivp = stop_deep_spin
    out = ROOT / "maneuvers" / (name + "_transient_fine.csv")
    if not out.exists():
        with contextlib.redirect_stdout(io.StringIO()):
            m.trial(name, True, check=True)
    q = pd.read_csv(out)
    assert np.isfinite(q.values).all()
    assert complete(name, q) or q.beta_deg.abs().iloc[-1] > 9
    return [name, round(q.beta_deg.abs().max(), 2), round(q.lat_g.abs().max(), 3)]


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    names = [f"trim_{v}_{s}" for v in (10, 16, 22) for s in (1, -1)]
    names += [
        f"drive{g}_{s}"
        for s, grid in [
            ("L", [30, 32, 32.5, 33, 34, 35, 36, 37, 37.5, 38, 39, 40, 42]),
            ("R", [26, 28, 28.5, 29, 29.5, 30, 32, 35]),
        ]
        for g in grid
    ]
    names += [
        "ramp_L",
        "ramp_R",
        "step",
        "slalom",
        "edgelift_L",
        "edgelift_R",
        "edgepower_L",
        "edgepower_R",
    ]
    with cf.ProcessPoolExecutor(max_workers=6) as pool:
        for f in cf.as_completed(pool.submit(job, n) for n in names):
            print(f.result(), flush=True)
