"""Compare tire yaw contributions on common nominal lever arms. No inverse-dynamics closure."""

import numpy as np
import pandas as pd
from samples import V, RESULT, direction, save, ac_input, bob_input, wheels
from events import stop

parts = ["front_lateral", "rear_lateral", "front_split", "rear_split", "aligning"]
extra = ["rear_split_tread", "rear_split_heading", "total"]


def terms(d, s):
    x = -V["cg"][0]
    xf, xr = x, x - V["wb"]
    yf, yr = V["front"]["track"] / 2, V["rear"]["track"] / 2
    Fx, Fy, Mz = [wheels(d, k) for k in ["Fx_N", "Fy_N", "Mz_Nm"]]
    h = np.radians(wheels(d, "heading_deg"))
    X = Fx * np.cos(h) - Fy * np.sin(h)
    Y = Fy * np.cos(h) + Fx * np.sin(h)
    tread = Fx * np.cos(h)
    out = (
        pd.DataFrame(
            {
                "front_lateral": xf * Y[:, :2].sum(axis=1),
                "rear_lateral": xr * Y[:, 2:].sum(axis=1),
                "front_split": yf * (X[:, 1] - X[:, 0]),
                "rear_split": yr * (X[:, 3] - X[:, 2]),
                "aligning": Mz.sum(axis=1),
                "rear_split_tread": yr * (tread[:, 3] - tread[:, 2]),
            }
        )
        * s
    )
    out["rear_split_heading"] = out.rear_split - out.rear_split_tread
    out["total"] = out[parts].sum(axis=1)
    arms_x = np.array([xf, xf, xr, xr])
    arms_y = np.array([yf, -yf, yr, -yr])
    assert np.max(abs(out.total.values - s * (arms_x * Y - arms_y * X + Mz).sum(axis=1))) < 1.0e-8
    assert np.max(abs(out.rear_lateral.values - s * xr * d.rear_Fy_N.values)) < 1.0e-8
    return out


def integrate(d, n, time_s):
    s = direction(n)
    u = d.iloc[: stop(d)]
    m = u[(u.time_s >= 1.92 - 1.0e-8) & (u.time_s <= time_s + 1.0e-8)].copy()
    assert abs(m.time_s.iloc[-1] - time_s) < 1.0e-8 and abs(m.time_s.iloc[0] - 1.92) < 1.0e-8
    t = m.time_s.to_numpy()
    p = terms(m, s)
    o = {
        "entry_yaw_dps": s * m.yaw_dps.iloc[0],
        "end_yaw_dps": s * m.yaw_dps.iloc[-1],
        "yaw_change_dps": s * (m.yaw_dps.iloc[-1] - m.yaw_dps.iloc[0]),
        "end_out_deg": -s * m.beta_deg.iloc[-1],
        "end_drive_Nm": m.torque_Nm.iloc[-1],
        "end_rear_load_N": m.rear_Fz_N.iloc[-1],
        "end_inside_rear_slip_pct": m["RL_kappa" if s == 1 else "RR_kappa"].iloc[-1] * 100,
    }
    for key in parts + extra:
        v = p[key].to_numpy()
        o[key + "_end_Nm"] = v[-1]
        o[key + "_Nms"] = np.sum(np.diff(t) * (v[1:] + v[:-1]) * 0.5)
    assert abs(sum(o[k + "_Nms"] for k in parts) - o["total_Nms"]) < 1.0e-7
    return o


def main():
    rot = pd.read_csv(RESULT / "rotation.csv")
    raw = rot[rot["case"].str.startswith("drive")]
    pairs = []
    moments = []
    for name, r in raw.groupby("case"):
        a, b = [r[r.model == model].iloc[0] for model in ["AC", "BobSim"]]
        assert a.target_pedal_pct == b.target_pedal_pct
        keys = dict(case=name, side=int(b.side), pedal_pct=b.target_pedal_pct)
        rec = {
            **keys,
            "bob_state": b.state,
            "ac_state": a.state,
            "bob_elapsed_s": b.elapsed_s,
            "ac_elapsed_s": a.elapsed_s,
            "delay_ms": (a.elapsed_s - b.elapsed_s) * 1000,
            "both_timed": int(a.hit * b.hit),
        }
        for variant in ["nominal", "unweighted", "margin"]:
            key = variant + "_s"
            rec[variant + "_delay_ms"] = (a[key] - b[key]) * 1000
        pairs.append(rec)
        if not b.hit:
            continue
        for mark, t in [("onset", b.primary_s), ("confirmed", b.primary_s + 0.042)]:
            if t > min(b.last_scored_s, a.last_scored_s) + 1.0e-8:
                continue
            bob = integrate(bob_input(name), name, t)
            ac = integrate(ac_input(name), name, t)
            for label, r0 in [
                ("BobSim", bob),
                ("AC", ac),
                ("AC - BobSim", {k: ac[k] - bob[k] for k in bob}),
            ]:
                moments.append({**keys, "mark": mark, "elapsed_s": t - 1.92, "model": label, **r0})
    p = save(pd.DataFrame(pairs).sort_values(["side", "pedal_pct"]), "rotation_pairs")
    m = save(moments, "yaw_moments")
    print("Time from onset of pedal ramp, AC minus BobSim (ms)")
    print(
        p[p.both_timed.eq(1)][
            ["case", "delay_ms", "nominal_delay_ms", "unweighted_delay_ms", "margin_delay_ms"]
        ]
        .round(1)
        .to_string(index=False)
    )
    print("At BobSim confirmation, AC minus BobSim (N m s)")
    print(
        m[(m.model == "AC - BobSim") & (m.mark == "confirmed")][
            ["case"] + [k + "_Nms" for k in parts + ["total"]]
        ]
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
