"""Evaluate the original BobSim reference lock law at the exact inputs to the DIL Lua function.
Residuals for common states, response at different states, and load-induced changes are distinct.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
import reference as r
from cases import PRIMARY

OUT = Path("/cause/results")
REPLAY = Path("/cause/replay")
drive = r.drive
assert drive["diff_use_lsd"] and drive["diff_driveSideTorqueSign"] == 1
J = r.VEH["rear"]["spin"] + drive["halfshaftLeftJEquivalent"]
B = 0.5 * r.VEH["rear"]["track"]


def common(dw, t):
    assert len(dw) == len(t)
    return np.fromiter((r.lock_force(w, m) for w, m in zip(dw, t)), dtype=float, count=len(dw))


def load(flag, n):
    with np.load(REPLAY / (flag + "_" + n + ".npz"), allow_pickle=False) as d:
        a = d["samples"].reshape(-1, 3)
        h = float(d["dt"]) / (1 if flag == "bob" else 24)
    return a, h


def rms(a):
    return np.sqrt(np.mean(a**2))


def one(n):
    sign = 1 if n.endswith("_L") else -1
    rows = []
    changes = []
    torques = []
    for flag in ["bob", "original", "R", "A"]:
        a, h = load(flag, n)
        w, t, f = a.T
        ref = common(w, t)
        delta = f - ref
        limit = 0.5 * J * abs(w) / (0.003 / 24 if flag == "bob" else h)
        assert np.all(f * w <= 1.0e-9)
        assert np.all(abs(ref) <= limit + 1e-8)
        rows.append(
            dict(
                case=n,
                source="BobSim samples" if flag == "bob" else "AC replay",
                mode="original" if flag == "bob" else flag,
                n=len(t),
                max_abs_dw_rad_s=np.max(abs(w)),
                max_abs_input_Nm=np.max(abs(t)),
                min_input_Nm=np.min(t),
                max_abs_lua_Nm=np.max(abs(f)),
                max_abs_error_Nm=np.max(abs(delta)),
                rms_error_Nm=rms(delta),
                would_limit_count=int((abs(ref) > limit + 1e-8).sum()),
                anti_overshoot_used_max=float(np.max(abs(ref) / np.maximum(limit, 1e-12))),
            )
        )
        assert np.max(abs(delta)) < 1e-9
        if flag == "bob":
            t_bob = np.arange(len(t)) * 0.006
            bob = CubicSpline(t_bob, a[:, :2], axis=0)
            continue
        assert np.isclose(h, 0.003 / 24) and (len(t_bob) - 1) * 48 == len(w)
        # Same time coordinates for both. Compare instantaneous torques at the start of each Euler substep.
        u = np.arange(len(t)) * (0.003 / 24)
        wb, tb = bob(u).T
        ta = -sign * f
        t0 = -sign * common(wb, tb)
        wswap = -sign * common(wb, t)
        tswap = -sign * common(w, tb)
        # Exact two-order average of finite input substitutions including the interaction.
        speed_part = 0.5 * ((wswap - ta) + (t0 - tswap))
        shaft_part = 0.5 * ((tswap - ta) + (t0 - wswap))
        assert np.allclose((t0 - ta), speed_part + shaft_part, atol=1e-10)
        step = 0.003 / 24
        scale = 2 * B / r.R * step
        changes.append(
            dict(
                case=n,
                AC_mode=flag,
                samples=len(w),
                duration_s=len(w) * step,
                bob_outer_lock_mean_Nm=np.mean(t0),
                ac_outer_lock_mean_Nm=np.mean(ta),
                outer_lock_diff_Nm=np.mean(t0 - ta),
                wheel_speed_part_Nm=speed_part.mean(),
                input_shaft_part_Nm=shaft_part.mean(),
                outer_lock_rms_diff_Nm=rms(t0 - ta),
                rms_diff_equal_speed_Nm=rms(t0 - wswap),
                rms_diff_equal_input_Nm=rms(t0 - tswap),
                rms_input_shaft_diff_Nm=rms(t - tb),
                rms_dw_diff_rad_s=rms(w - wb),
                bob_minus_ac_clutch_yaw_Nms=(t0 - ta).sum() * scale,
                yaw_from_dw_Nms=speed_part.sum() * scale,
                yaw_from_shaft_Nms=shaft_part.sum() * scale,
            )
        )
        cols = dict(
            t_s=u[::24],
            bob_interval_mean_Nm=t0.reshape(-1, 24).mean(axis=1),
            ac_interval_mean_Nm=ta.reshape(-1, 24).mean(axis=1),
            bob_dw_rad_s=sign * wb[::24],
            ac_dw_rad_s=sign * w[::24],
            bob_shaft_Nm=tb[::24],
            ac_shaft_Nm=t[::24],
            bob_to_outside_Nm=t0[::24],
            ac_to_outside_Nm=ta[::24],
            swap_dw_to_outside_Nm=wswap[::24],
            swap_shaft_to_outside_Nm=tswap[::24],
            bob_minus_ac_yaw_Nms=(t0 - ta).cumsum()[23::24] * scale,
        )
        torques.append(pd.DataFrame(cols).assign(case=n, AC_mode=flag))
    return rows, changes, torques


if __name__ == "__main__":
    tests = []
    effects = []
    signals = []
    for n in PRIMARY:
        rows, change, traces = one(n)
        tests += rows
        effects += change
        signals += traces
    d = pd.DataFrame(tests)
    e = pd.DataFrame(effects)
    d.to_csv(OUT / "identical_inputs.csv", index=False, float_format="%.12g")
    e.to_csv(OUT / "lock_effects.csv", index=False, float_format="%.10g")
    pd.concat(signals, ignore_index=True).to_csv(OUT / "lock_traces.csv", index=False, float_format="%.10g")
    # Independent impulse estimates from the measured wheel speeds and rear forces.
    orig = e[e.AC_mode.eq("original")].set_index("case")
    est = pd.read_csv(OUT / "ac_minus_bob_drive.csv").set_index("case")
    mismatch = (orig.bob_minus_ac_clutch_yaw_Nms + est.lock_yaw_impulse_Nms).abs()
    print(
        "Common states",
        d.n.sum(),
        "max lock gap",
        d.max_abs_error_Nm.max(),
        "limit used",
        d.anti_overshoot_used_max.max(),
    )
    print("Worst integrated impulse difference across calculations", mismatch.max())
    print(
        e.groupby("AC_mode")[
            [
                "outer_lock_rms_diff_Nm",
                "rms_diff_equal_speed_Nm",
                "rms_diff_equal_input_Nm",
                "bob_minus_ac_clutch_yaw_Nms",
                "yaw_from_dw_Nms",
                "yaw_from_shaft_Nms",
            ]
        ]
        .mean()
        .round(4)
        .to_string()
    )
    print(
        orig[["bob_minus_ac_clutch_yaw_Nms", "yaw_from_dw_Nms", "yaw_from_shaft_Nms"]].round(3).to_string()
    )
    assert mismatch.max() < 0.1
