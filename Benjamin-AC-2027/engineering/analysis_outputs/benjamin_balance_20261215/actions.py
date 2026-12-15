"""Separate qualitative braking / lift observations. Identify lock from wheel speed, not fitted tire force."""

import numpy as np
import pandas as pd
from samples import scenarios, bob_input, ac_input, direction, V, save, AC
from events import first, at, time_of


def sustained(t, mask):
    # From the first through last sample, inclusive of at least 42 ms.
    n = int(round(0.042 / (t.iloc[1] - t.iloc[0]))) + 1
    runs = np.convolve(mask.astype(int), np.ones(n), mode="valid")
    i = first(runs >= n)
    return t.iloc[i] if i < len(runs) else np.nan


def describe(n, q, ref, model):
    s = direction(n)
    start = 2.70 if n.startswith("edge") else (1.95 if n.startswith("release") else 1.92)
    bstart = 2.82 if n.startswith("edge") else 1.98
    i = "FL" if s == 1 else "FR"
    o = "FR" if s == 1 else "FL"
    u = q[q.time_s >= start - 1.0e-9].copy()
    t = u.time_s
    out = -s * u.beta_deg
    yaw = s * u.yaw_dps
    turn = s * u.yaw_rps / u.speed_mps
    a = s * u.lat_g
    now = first(t >= start + 0.3 - 1.0e-8)
    w = u[t <= start + 0.6]
    lock = lambda corner: sustained(
        t, abs(u[corner + "_omega"]) * V["tire"]["UNLOADED_RADIUS"] < 0.05 * u.speed_mps
    )
    ti = lock(i)
    to = lock(o)
    entryyaw = yaw.iloc[0]
    ja = yaw.idxmax()
    z = dict(
        case=n,
        model=model,
        side=s,
        start_s=start,
        brake_pct=100 * u.brake.max(),
        initial_lat_g=a.iloc[0],
        initial_yaw_dps=entryyaw,
        initial_out_deg=out.iloc[0],
        initial_mps=u.speed_mps.iloc[0],
        peak_yaw_dps=yaw.max(),
        gain_dps=yaw.max() - entryyaw,
        t_to_peak_s=t.loc[ja] - start,
        yaw_at_300ms_dps=yaw.iloc[now],
        out_at_300ms_deg=out.iloc[now],
        peak_out_deg=out.max(),
        peak_out_rise_deg=out.max() - out.iloc[0],
        first600_peak_out_deg=-min(s * w.beta_deg),
        last_out_deg=out.iloc[-1],
        last_yaw_dps=yaw.iloc[-1],
        last_mps=u.speed_mps.iloc[-1],
        last_lat_g=a.iloc[-1],
        min_lat_g=a.min(),
        final_curvature_ratio=turn.iloc[-1] / turn.iloc[0],
        min_inside_kappa=u[i + "_kappa"].min(),
        min_outside_kappa=u[o + "_kappa"].min(),
        lock_in_s=ti,
        lock_out_s=to,
        lock_from_brake_s=ti - bstart,
        lock_in=int(np.isfinite(ti)),
        lock_out=int(np.isfinite(to)),
        first_slip_out_s=time_of(u, u.out_slip > 0),
        slip_out_pct=np.mean(u.out_slip) * 100,
        min_inside_Fz_N=u[i + "_Fz_N"].min(),
        max_outside_Fz_N=u[o + "_Fz_N"].max(),
    )
    if ref is not None:
        r = s * at(ref.time_s, ref.yaw_dps, t)
        z["yaw_vs_hold_at300_dps"] = yaw.iloc[now] - r[now]
        z["yaw_vs_hold_peak_dps"] = max(yaw - r)
        z["yaw_vs_hold_min_dps"] = min(yaw - r)
    return z


def run(partial=False):
    entries = []
    for n in scenarios():
        if not n.startswith(("brk", "release", "edge", "corner")):
            continue
        key = (
            None
            if n.startswith("release")
            else ("edgehold_" if n.startswith("edge") else "corner_") + n[-1]
        )
        if partial and (not (AC / (n + ".npz")).exists() or key and not (AC / (key + ".npz")).exists()):
            continue
        for sim, fn in [("BobSim", bob_input), ("AC", ac_input)]:
            entries.append(describe(n, fn(n), fn(key) if key else None, sim))
    d = pd.DataFrame(entries)
    if not partial:
        save(d, "actions")
    print(
        d.pivot(index="case", columns="model", values=["lock_from_brake_s", "peak_out_deg", "gain_dps"])
        .round(3)
        .to_string()
    )


if __name__ == "__main__":
    import sys

    run("--partial" in sys.argv)
