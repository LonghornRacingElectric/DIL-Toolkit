"""One-way mechanism tests in the same continuous BobSim benchmark. Never modifies sources."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
import sys
import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
import maneuvers as m
import reference as r
from transients import stop_deep_spin
from experiment import input_at, plan
from cases import CENTRAL as PRINCIPAL, CHECKS as CROSS

ROOT = Path("/cause/runs")
RECORDS = Path("/balance")
# Nominal change in yaw inertia left after the 60% wheel-center compensation.
DJ = 30.579627807063467 * (1.0 - 0.6)
OFFSETS = {"T", "B", "L", "TB", "TL", "BL", "TBL"}
FLAGS = {
    "base",
    "z",
    "j",
    "zj",
    "F",
    "R",
    "A",
    "Aj",
    "Rj",
    "Fj",
    "M",
    "D",
    "Mi",
    "Mo",
    "p",
    "zp",
    "pj",
    "zpj",
    "motor",
    "Rbefore",
    "Rafter",
    "Rhold",
    "Rhalf",
    "Rself",
    "Rfixed",
} | OFFSETS


def static_delta(side, flag):
    # Independent matched maintenance-pedal holds, all before throttle pickup.
    ctrl = pd.read_csv(RECORDS / "telemetry" / ("corner_" + side + ".csv"))
    ctrl = ctrl[(ctrl.time_s >= 1.62) & (ctrl.time_s < 1.92)]
    assert len(ctrl) == 50 and (ctrl.scored == 1).all()
    delta = np.array(
        [(ctrl["ac_" + i + "_Fz_N"] - ctrl["bob_" + i + "_Fz_N"]).mean() for i in ["FL", "FR", "RL", "RR"]]
    )
    share = np.array(r.VEH["Fz"]) / np.sum(r.VEH["Fz"])
    total = delta.sum() * share
    balance = np.repeat((delta - total).reshape(2, 2).mean(axis=1), 2)
    transfer = delta - total - balance
    assert np.isclose(balance.sum(), 0.0) and np.allclose(transfer.reshape(2, 2).sum(axis=1), 0.0)
    return sum(v for k, v in zip(["T", "B", "L"], [total, balance, transfer]) if k in flag)


class Test(r.Reference):
    active = False

    def command(self, name, t):
        self.t = float(t)
        self.active = True
        return input_at(name, t)

    def _tire_forces(self, normal_loads, slip_angles, slip_ratios, camber_rad, inputs):
        self.actual = normal_loads
        if self.active and self.prescribe:
            nz = normal_loads.copy()
            if self.flag in OFFSETS or self.flag == "Rfixed":
                # Ramp by the common handwheel fraction. No power-run target signals used.
                nz += abs(input_at(self.scene, self.t)[2]) / 18.0 * self.bias
            else:
                z = self.signal(self.t)
            mode = self.mode
            if mode in ("F", "A"):
                nz[:2] = z[:2]
            if mode in ("R", "A"):
                nz[2:] = z[2:]
            if mode in ("Rbefore", "Rafter", "Rhold", "Rhalf", "Rself"):
                # Complementary 60 ms cosine fades avoid a step change in relaxation lengths.
                edge = 2.28 if mode == "Rhold" else 1.92
                u = min(1.0, max(0.0, (self.t - edge) / 0.060))
                mix = 0.5 - 0.5 * np.cos(np.pi * u)
                if mode == "Rbefore":
                    mix = 1.0 - mix
                if mode == "Rhalf":
                    mix = 0.5
                if mode == "Rself":
                    mix = 1.0
                nz[2:] += mix * (z[2:] - nz[2:])
            if mode == "M":  # Same axle total as recorded, preserve simulated load transfer.
                nz[2:] += (sum(z[2:]) - sum(nz[2:])) * 0.5
            if mode == "D":  # Same axle difference as recorded, preserve simulated axle total.
                q = 0.5 * ((z[2] - z[3]) - (nz[2] - nz[3]))
                nz[2] += q
                nz[3] -= q
            if mode in ["Mi", "Mo"]:
                j = 2 if (self.s == 1) == (mode == "Mi") else 3
                nz[j] = z[j]
            if self.flag not in OFFSETS:
                assert (nz >= -1.0e-3).all(), (self.mode, self.t, nz)
            normal_loads = np.maximum(nz, 0.0)
        self.used = normal_loads
        return super()._tire_forces(normal_loads, slip_angles, slip_ratios, camber_rad, inputs)

    def solve(self, state, *args, **kwargs):
        if self.active and self.flag == "motor" and self.t >= 1.92:
            args = (args[0], float(self.delivered(self.t)), *args[2:])
        q, o = super().solve(state, *args, **kwargs)
        if self.prescribe and self.active:
            # Hand off the imposed tire input to the relaxation lengths as well.
            # Upstream spring/hub equations remain unaltered. Fz export denotes MF input.
            o = replace(o, normal_loads_n=self.used)
        if self.z:
            rot = r._body_to_world_rotation(state[3:6])
            q[2] -= (
                self.z
                * (rot[2, 1] / rot[2, 2])
                * sum(o.wheel_forces_body_n[:, 1])
                / self.parameters.mass_kg
            )
        if self.pitch:
            # Moment of sprung gravity about the combined reference in the pitch equation.
            # x_s < 0 is aft. Gravity is negative z, so -x_s Fz is negative.
            R = r._body_to_world_rotation(state[3:6])
            dp = (r.VEH["sprung_cg"][0] - r.VEH["cg"][0]) * r.VEH["sprung"] * r.G * R[2, 2] * self.pitch
            q[3:6] += np.linalg.solve(self.parameters.sprung_inertia, [0.0, dp, 0.0])
        if self.dj:
            # Reconstruct the exact Euler torque including aligning torque. Apply extra
            # yaw inertia to both angular acceleration and gyroscopic terms.
            w = state[17:20]
            I = self.parameters.sprung_inertia
            new = I.copy()
            new[2, 2] += self.dj
            q[3:6] = np.linalg.solve(new, I @ q[3:6] - np.cross(w, (new - I) @ w))
        return q, o


def make(name, flag):
    assert flag in FLAGS, flag
    obj = Test(r.create(41).parameters)
    obj.s = 1 if name.endswith("_L") else -1
    obj.flag = flag
    obj.pitch = float("p" in flag)
    obj.z = float("z" in flag)
    obj.dj = DJ * float("j" in flag)
    obj.mode = flag.replace("j", "").replace("z", "")
    obj.prescribe = obj.mode in ["A", "R", "F", "M", "D", "Mi", "Mo", "Rbefore", "Rafter", "Rhold", "Rhalf"]
    if flag == "motor":
        with np.load(RECORDS / "ac" / (name + ".npz"), allow_pickle=False) as z:
            T = z["x"][int(z["pre"]) :, 26].astype("float64") * r.gr
            assert z["case"] == name and z["mode"] == 1 and z["mirror"] == 0
        obj.delivered = CubicSpline(np.arange(len(T)) * 0.003 + 0.0015, T)
    if flag in OFFSETS or flag == "Rfixed":
        obj.prescribe = True
        obj.bias = static_delta(name[-1], "TBL" if flag == "Rfixed" else flag)
        if flag == "Rfixed":
            obj.bias[:2] = 0.0
        obj.scene = name
    elif flag == "Rself":
        obj.prescribe = True
        q = pd.read_csv(RECORDS / "bob/maneuvers" / (name + "_transient_fine.csv"))
        ts = q.time_s.values
        f = q[["FL_Fz_N", "FR_Fz_N", "RL_Fz_N", "RR_Fz_N"]].values
        # The donor may stop early. Hold its last sample after cutoff. Never score the tail.
        spline = CubicSpline(ts, f, axis=0)
        obj.signal = lambda t: spline(min(t, ts[-1]))
    elif obj.prescribe:
        with np.load(RECORDS / "ac" / (name + ".npz"), allow_pickle=False) as z:
            f = z["x"][int(z["pre"]) :, [43, 73, 103, 133]].astype("float64")
            assert z["case"] == name and z["mode"] == 1 and z["mirror"] == 0
        obj.signal = CubicSpline(np.arange(len(f)) * 0.003, f, axis=0)
    return obj


def job(task):
    flag, name = task
    out = ROOT / flag
    dest = out / "maneuvers" / (name + "_transient_fine.csv")
    if not dest.exists():
        out.mkdir(exist_ok=True, parents=True)
        obj = make(name, flag)
        m.create = lambda n: obj
        m.SRC = out
        m.SCENES[name] = plan(name)
        m.command = obj.command
        m.solve_ivp = stop_deep_spin
        m.trial(name, True, check=True)
        if flag == "motor":
            q = pd.read_csv(dest)
            q["controller_Nm"] = q.torque_Nm
            idx = q.time_s >= 1.92
            q.loc[idx, "torque_Nm"] = obj.delivered(q.time_s[idx])
            q.to_csv(dest, index=False, float_format="%.10g")
    d = pd.read_csv(dest)
    assert np.isfinite(d.values).all()
    assert abs(d.time_s.iloc[-1] - plan(name)[1]) < 0.0061 or abs(d.beta_deg.iloc[-1]) > 9
    t = 1.92 + (0.966 if name.endswith("_L") else 1.122)
    return [
        flag,
        name,
        *[
            round(abs(np.interp(t, d.time_s, d[k])), 4) if d.time_s.iloc[-1] >= t - 1.0e-6 else None
            for k in ("beta_deg", "yaw_rps")
        ],
    ]


if __name__ == "__main__":
    variants = sys.argv[1].split(",")
    cases = sys.argv[2:] or PRINCIPAL
    if cases == ["cross"]:
        cases = CROSS
    ROOT.mkdir(exist_ok=True, parents=True)
    assert len(set(variants)) == len(variants) and len(set(cases)) == len(cases)
    with ProcessPoolExecutor(max_workers=6) as pool:
        tasks = [pool.submit(job, (v, n)) for v in variants for n in cases]
        for f in as_completed(tasks):
            print(f.result(), flush=True)
