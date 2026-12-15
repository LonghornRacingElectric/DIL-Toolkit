"""Run independent time histories in the frozen BobSim 2027 environment.
Plug in the common inputs and a new output directory only. Do not edit the integration code.
"""

from pathlib import Path
import sys, contextlib, io
from scipy.integrate import solve_ivp
import concurrent.futures as cf
import numpy as np
import pandas as pd
import maneuvers as m
from experiment import plan, input_at, scenarios, STOPPED, LONG

root = Path("/balance/bob")


def bounded_step_bdf(fun, span, initial, **kwargs):
    # SciPy's adaptive finite-difference perturbations can overflow for cyclic
    # states at zero input. Only change the numerical Jacobian, never the RHS.
    def jac(t, z):
        dz = fun(t, z)
        out = np.zeros((len(z), len(z)))
        for j in range(len(z)):
            if j < 2 or 10 <= j < 14:
                continue
            u = z.copy()
            h = 1.0e-7 * max(1.0, abs(z[j]))
            u[j] += h
            out[:, j] = (fun(t, u) - dz) / h
        return out

    assert kwargs["method"] == "BDF"
    return solve_ivp(fun, span, initial, **{**kwargs, "jac": jac})


def stop_deep_spin(fun, span, initial, **kwargs):
    def event(t, z):
        return np.tan(np.deg2rad(10)) * z[14] - abs(z[15])

    event.terminal = True
    event.direction = -1
    return bounded_step_bdf(fun, span, initial, **{**kwargs, "events": event})


def complete(name, q):
    if abs(q.time_s.iloc[-1] - plan(name)[1]) < 0.006001:
        return True
    return name in STOPPED + LONG and abs(q.beta_deg.iloc[-1]) > 9 and q.time_s.iloc[-1] > 1.92


def compute(key):
    name, fine = key
    dest = root / "maneuvers" / (name + "_transient" + ("_fine" if fine else "") + ".csv")
    m.SRC = root
    m.solve_ivp = (
        stop_deep_spin if name in STOPPED + LONG else (bounded_step_bdf if name == "coast" else solve_ivp)
    )
    m.command = input_at
    m.SCENES[name] = plan(name)
    if not dest.exists():
        with contextlib.redirect_stdout(io.StringIO()):
            m.trial(name, True, check=fine)
    q = pd.read_csv(dest)
    assert np.isfinite(q.values).all()
    assert complete(name, q)
    assert np.allclose(
        q[["gas", "brake", "hand_deg"]].values, [input_at(name, t) for t in q.time_s], rtol=1e-7, atol=1e-7
    )
    print(
        name,
        ("fine" if fine else "default"),
        "yaw",
        round(abs(q.yaw_rps).max() * 180 / np.pi, 2),
        "beta",
        round(abs(q.beta_deg).max(), 3),
        "peak g",
        round(abs(q.lat_g).max(), 3),
        "peak k",
        round(q[["RL_kappa", "RR_kappa"]].abs().max().max(), 3),
        flush=True,
    )
    return name


if __name__ == "__main__":
    args = sys.argv[1:]
    names = [n for n in args if not n.startswith("--")] or scenarios() + LONG
    fine = "--coarse" not in args
    (root / "maneuvers").mkdir(exist_ok=True, parents=True)
    with cf.ProcessPoolExecutor(max_workers=7) as pool:
        jobs = [pool.submit(compute, (name, fine)) for name in names]
        for f in cf.as_completed(jobs):
            f.result()
    print("OK", len(names), flush=True)
