"""Source-level checks on the frozen reduced 14-DOF model. Run in Docker only."""

import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
import reference as r
import maneuvers as m
from transients import stop_deep_spin, bounded_step_bdf
from experiment import input_at, plan, STOPPED, LONG
from cases import PRIMARY

ROOT = Path("/audit")
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
RAW = ROOT / "raw"
RAW.mkdir(exist_ok=True)
BASE = Path("/balance")
V = r.VEH
M, MS, g = V["mass"], V["sprung"], r.G
W = M * g
offset = np.subtract(V["sprung_cg"], V["cg"])
wheels = ["FL", "FR", "RL", "RR"]
TESTS = PRIMARY + ["coast", "corner_L", "corner_R", "brake", "rolling", "slalom", "ramp_L", "ramp_R"]


class Monitor(r.Reference):
    """Record exactly what enters the tire force routine and confirm its connection to the spring loads."""

    def _tire_forces(self, z, *args):
        self.mfload = z.copy()
        return super()._tire_forces(z, *args)

    def solve(self, state, *args, **kwargs):
        q, o = super().solve(state, *args, **kwargs)
        self.sample = o
        self.acc = q
        return q, o


def monitor():
    return Monitor(r.create(41).parameters)


def record(model, state, q, o):
    rot = r._body_to_world_rotation(state[3:6])
    omg = state[17:20]
    up = rot[2]
    p = model.parameters
    mu = np.array(p.unsprung_mass_kg)
    az = up @ (q[:3] + np.cross(omg, state[14:17]))
    dcg = up @ (np.cross(q[3:6], offset) + np.cross(omg, np.cross(omg, offset)))
    zspr = state[2] + up @ offset
    uns = mu @ q[6:10]
    dPz = MS * (az + dcg) + uns
    f = o.wheel_forces_body_n
    load = np.sum(o.normal_loads_n)
    bodyX, bodyY, bodyZ = f.sum(axis=0)
    assert abs(load - bodyZ) < 1e-7
    assert abs(q - model.acc).max() < 1.0e-7
    mf = model.mfload
    spring = (
        np.array(p.static_wheel_loads_n)
        - np.array(p.tire_vertical_stiffness_n_per_m) * state[6:10]
        - np.array(p.tire_vertical_damping_n_s_per_m) * state[20:24]
    )
    assert np.allclose(mf, np.maximum(0, spring), rtol=0, atol=1e-7)
    assert np.array_equal(mf, o.normal_loads_n)
    dy = MS / M * up[1] * bodyY
    dx = MS / M * up[0] * bodyX
    cos_loss = (up[2] - 1) * (load - mu.sum() * g - uns)
    # Rotation of the already assembled [Fx_body,Fy_body,Fz] is a check of a different convention.
    # Fz at contact and the actual R20 input remain the unprojected tire spring force.
    zz = up @ [bodyX, bodyY, bodyZ]
    return dict(
        normal_N=load,
        compression_sum_N=spring.sum(),
        mf_sum_N=mf.sum(),
        world_vector_z_N=zz,
        body_world_ref_accel_mps2=az,
        sprung_offset_term_N=MS * dcg,
        unsprung_inertia_N=uns,
        dPz_N=dPz,
        z_moment_kg_m=MS * zspr + mu @ state[6:10],
        vertical_momentum_kg_mps=MS * (up @ (state[14:17] + np.cross(omg, offset))) + mu @ state[20:24],
        error_N=load - W - dPz,
        ref_error_N=load - W - MS * az - uns,
        projected_lateral_N=dy,
        projected_longitudinal_N=dx,
        normal_projection_N=cos_loss,
        front_N=mf[0] + mf[1],
        rear_N=mf[2] + mf[3],
        min_N=min(mf),
        roll_deg=np.rad2deg(state[3]),
        pitch_deg=np.rad2deg(state[4]),
        body_Fx_N=bodyX,
        body_Fy_N=bodyY,
        **{k + "_N": mf[j] for j, k in enumerate(wheels)},
    )


def transient(name):
    task = RAW / (name + ".csv")
    model = monitor()
    m.create = lambda _: model
    m.SRC = Path("/tmp/check")
    m.SRC.mkdir(exist_ok=True)
    m.command = input_at
    m.SCENES[name] = plan(name)
    solve = (
        stop_deep_spin if name in STOPPED + LONG else (bounded_step_bdf if name == "coast" else solve_ivp)
    )

    def capture(fun, *a, **kw):
        sol = solve(fun, *a, **kw)
        assert sol.success
        rows = []
        for t, y in zip(sol.t, sol.y.T):
            dz = fun(t, y)
            rows.append(dict(time_s=t, **record(model, y, dz[14:28], model.sample)))
        model.table = pd.DataFrame(rows)
        return sol

    m.solve_ivp = capture
    m.trial(name, True, check=True)
    q = model.table
    f = Path("maneuvers") / (name + "_transient_fine.csv")
    prev = pd.read_csv(BASE / "bob" / f)
    repeat = pd.read_csv(m.SRC / f)
    assert len(prev) == len(repeat) == len(q)
    assert np.allclose(q.time_s, prev.time_s)
    for k in wheels:
        assert abs(q[k + "_N"] - prev[k + "_Fz_N"]).max() < 0.05
    assert abs(repeat.beta_deg - prev.beta_deg).max() < 0.001
    assert (
        (
            abs(
                q.ref_error_N + q.projected_lateral_N + q.projected_longitudinal_N + q.normal_projection_N
            )[q.min_N > 0]
        ).max()
        < 1.0e-6
    )
    q.to_csv(task, index=False, float_format="%.14g")
    return name


if __name__ == "__main__":
    if sys.argv[1] in ["transient", "both"]:
        with ProcessPoolExecutor(max_workers=5) as pool:
            print("Cases checked", len(list(pool.map(transient, TESTS))))
    if sys.argv[1] in ["steady", "both"]:
        from equilibrium import steady

        steady()
