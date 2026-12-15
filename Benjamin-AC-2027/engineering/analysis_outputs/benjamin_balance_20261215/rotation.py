"""Separate finite sideslip warnings from corroborated rear-led rotation at constant handwheel."""

import numpy as np
import pandas as pd
from samples import direction, AC, BASE, LONG, SYMM, scenarios, ac_input, bob_input, save, STEER
from actions import sustained
from events import stop, crossing, time_of


def measure(n, model, q, group="normal"):
    s = direction(n)
    t0 = 2.7 if n.startswith("edge") else 1.92
    onset = int(q.time_s.searchsorted(t0 - 1.0e-7))
    end = stop(q)
    # Work on the original output clock. The AC comparison grid is checked independently.
    step = int(round(0.060 / q.time_s.iloc[1]))
    y = q.time_s
    beta = -s * q.beta_deg
    omega = s * q.yaw_dps
    rear_delta = -s * q.front_minus_rear_deg
    rear_simple = s * ((q.RL_alpha_deg + q.RR_alpha_deg) - (q.FL_alpha_deg + q.FR_alpha_deg)) * 0.5
    steer = s * q.front_angle_deg
    ratio = s * q.geom_deg / steer.clip(lower=0.001)
    ratio_nom = s * q.geom_deg / (s * q.hand_deg / STEER).clip(lower=0.001)
    growth = (beta - beta.shift(step)) / 0.06
    moving = (beta >= 2) & (growth > 0) & (y >= t0)
    tests = {
        "primary": moving & (ratio > 1) & (rear_delta > 0),
        "nominal": moving & (ratio_nom > 1) & (rear_delta > 0),
        "unweighted": moving & (ratio > 1) & (rear_simple > 0),
        "margin": moving & (ratio > 1.03) & (rear_delta > 0.10),
    }
    w = slice(onset, end)
    record = dict(
        case=n,
        model=model,
        group=group,
        side=s,
        entry_s=t0,
        hand_abs_deg=abs(q.hand_deg.iloc[onset]),
        target_pedal_pct=float(n[5:-2])
        if n.startswith("drive")
        else (float(n[4:-2]) if n.startswith("long") else q.gas.max() * 100.0),
        peak_rear_minus_front_deg=rear_delta.iloc[w].max(),
        peak_yaw_ratio=ratio.iloc[w].max(),
        last_scored_s=y.iloc[end - 1],
        max_abs_yaw_dps=omega.iloc[w].max(),
        max_beta_out_deg=beta.iloc[w].max(),
        warning_s=crossing(y.iloc[w], beta.iloc[w], 5.0),
        first_slip_exit_s=time_of(q, q.out_slip > 0),
        first_beta8_s=time_of(q, abs(q.beta_deg) >= 8),
        clock_ms=1000 * q.time_s.iloc[1],
        capped=int(end < len(q)),
    )
    for key, m in tests.items():
        record[key + "_s"] = sustained(y.iloc[w], m.iloc[w])
    t = record["primary_s"]
    record["elapsed_s"] = t - t0
    record["hit"] = int(np.isfinite(t))
    record["state"] = "rear-led" if record["hit"] else ("cut short" if record["capped"] else "no marker")
    if np.isfinite(t):
        j = y.searchsorted(t)
        j2 = y.searchsorted(t + 0.042 - 1.0e-8)
        assert j2 < end
        for key, values in [
            ("yaw_dps", omega),
            ("out_deg", beta),
            ("yaw_ratio", ratio),
            ("rear_minus_front_deg", rear_delta),
            ("front_deg", s * q.front_alpha_deg),
            ("rear_deg", s * q.rear_alpha_deg),
            ("rear_kappa", q.peak_rear_kappa),
            ("min_load_N", q.min_load_N),
            ("lateral_g", s * q.lat_g),
            ("out_rate_dps", growth),
        ]:
            record["onset_" + key] = values.iloc[j]
            record["confirm_" + key] = values.iloc[j2]
    return record


def run(partial=False, baseline_only=False):
    rows = []
    for n in scenarios() + LONG:
        if not n.startswith(("drive", "corner", "brk", "edge", "long", "pulse")):
            continue
        if partial and not (AC / (n + ".npz")).exists():
            continue
        for model, fn in [("AC", ac_input), ("BobSim", bob_input)]:
            q = fn(n)
            rows.append(measure(n, model, q))
    df = pd.DataFrame(rows)
    if not partial:
        save(df, "rotation")
        from events import snapshot

        paired = []
        for event in df[(df.model == "BobSim") & (df.hit == 1)].itertuples():
            n = event.case
            for k, instant in [("onset", event.primary_s), ("confirmed", event.primary_s + 0.042)]:
                b, a = bob_input(n), ac_input(n)
                if instant > min(q.time_s.iloc[stop(q) - 1] for q in (b, a)) + 1.0e-8:
                    continue
                for sim, u in [("BobSim", b), ("AC", a)]:
                    z = snapshot(u, n, sim, instant, k)
                    z["rear_minus_front_deg"] = z["signed_rear_alpha_deg"] - z["signed_front_alpha_deg"]
                    z["yaw_ratio"] = np.interp(instant, u.time_s, u.geom_deg) / np.interp(
                        instant, u.time_s, u.front_angle_deg
                    )
                    paired.append(z)
        save(paired, "at_bob_rotation")
    for (m, s), u in df[df.case.str.startswith("drive")].groupby(["model", "side"]):
        print(
            m,
            s,
            "first tested rear-led rotation by diagnostic",
            {
                k: u.loc[u[k + "_s"].notna(), "target_pedal_pct"].min()
                for k in ("primary", "nominal", "unweighted", "margin")
            },
        )
    print(
        df[df.case.isin(["drive35_L", "drive36_L", "drive32_R", "drive35_R"])][
            [
                "case",
                "model",
                "elapsed_s",
                "state",
                "peak_yaw_ratio",
                "peak_rear_minus_front_deg",
                "confirm_rear_minus_front_deg",
                "confirm_yaw_ratio",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    if not partial and not baseline_only:
        more = []
        from experiment import VERIFY

        for g, keys in [
            ("mirror", SYMM),
            ("off", BASE),
            ("repeat", BASE),
            ("verify1", VERIFY),
            ("verify2", VERIFY),
        ]:
            for n in keys:
                if not n.startswith(("drive", "edgepower", "pulse")):
                    continue
                more.append(measure(n, "AC", ac_input(n, g), g))
                if g == "mirror":
                    more.append(measure(n, "BobSim", bob_input(n, g), g))
        save(more, "rotation_controls")


if __name__ == "__main__":
    import sys

    run("--partial" in sys.argv, "--baseline" in sys.argv)
