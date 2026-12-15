"""Score synchronized telemetry and report operational markers without equating them to stability limits."""

import sys
import numpy as np
import pandas as pd
from samples import (
    read_pair,
    ac_input,
    bob_input,
    scenarios,
    AC,
    LONG,
    CORE,
    OPEN,
    EXTRA_COLS,
    DATA,
    save,
    wheels,
    direction,
    plan,
)
from events import pickup, bracket, timing, snapshot, stop

SCALARS = [
    "speed_mps",
    "acc_g",
    "lat_g",
    "yaw_dps",
    "beta_deg",
    "roll_deg",
    "pitch_deg",
    "front_alpha_deg",
    "rear_alpha_deg",
    "front_Fy_N",
    "rear_Fy_N",
    "rear_Fz_N",
    "front_Fz_N",
    "torque_Nm",
    "rpm",
    "y_m",
    "s_m",
    "hand_deg",
    "front_angle_deg",
]
CHANNELS = [
    "Fz_N",
    "alpha_deg",
    "kappa",
    "Fy_N",
    "Fx_N",
    "camber_deg",
    "omega",
    "Mz_Nm",
    "heading_deg",
    "jounce_mm",
]
LABELS = {
    "step": "Step steer",
    "slalom": "Slalom",
    "chirp": "Frequency sweep",
    "trail": "Trail braking",
    "brake": "Straight braking",
    "exit": "Unwinding exit",
    "hairpin": "Hairpin",
    "chicane": "Chicane",
    "rolling": "Rolling acceleration",
    "coast": "Coastdown",
    "ramp": "Slow steer ramp",
    "dwell": "Sine with dwell",
    "corner": "Held corner",
    "release": "Throttle lift",
    "edgehold": "Limit hold",
    "edgelift": "Limit lift",
    "edgebrush": "Limit brake brush",
    "edgebrake": "Limit braking",
    "edgepower": "Limit power",
}


def label(n):
    if n in LABELS:
        return LABELS[n]
    s = n[-1]
    mode = n[:-2]
    if mode.startswith("pulse"):
        return f"Lift at {int(mode[5:]) * 0.01:.2f} s · {s}"
    if mode.startswith("drive"):
        return f"Power {mode[5:]}% {s}"
    if mode.startswith("long"):
        return f"Long power {mode[4:]}% {s}"
    if mode.startswith("brk"):
        return f"Brake {mode[3:]}% {s}"
    return LABELS[mode] + " " + s


def set_name(n):
    if n.startswith("pulse"):
        return "pulse"
    if n.startswith("drive"):
        return "pickup"
    if n.startswith("long"):
        return "duration"
    if n.startswith("edge"):
        return "at_limit"
    if n.startswith(("brk", "corner")):
        return "brake_control"
    if n.startswith("ramp"):
        return "steer_to_limit"
    if n in CORE:
        return "standard"
    return "additional"


def metrics(n, b, a, k, longform):
    B = b.iloc[:k]
    A = a.iloc[:k]
    assert len(A) == len(B) == k and k > 2
    row = dict(
        case=n,
        label=label(n),
        family=set_name(n),
        start_mps=B.speed_mps.iloc[0],
        last_s=B.time_s.iloc[-1],
        ticks=k,
    )
    for key in SCALARS + CHANNELS:
        if key in CHANNELS:
            x, y = wheels(B, key), wheels(A, key)
        else:
            x, y = B[key].values, A[key].values
        err = y - x
        rms = np.sqrt(np.mean(err**2))
        row[key + "_rms"] = rms
        if longform is not None:
            longform.append(
                dict(
                    case=n,
                    channel=key,
                    score_end_s=B.time_s.iloc[-1],
                    n=err.size,
                    mean_error=np.mean(err),
                    rms_error=rms,
                    mean_abs_error=np.mean(abs(err)),
                    p95_abs_error=np.percentile(abs(err), 95),
                    max_abs_error=abs(err).max(),
                    bob_abs_peak=max(abs(x.ravel())),
                    ac_abs_peak=max(abs(y.ravel())),
                )
            )
    for key in ["lat_g", "yaw_dps", "beta_deg", "roll_deg", "acc_g"]:
        row["bob_peak_" + key] = abs(B[key]).max()
        row["ac_peak_" + key] = abs(A[key]).max()
    dx, dy = A.s_m.to_numpy() - B.s_m.to_numpy(), A.y_m.to_numpy() - B.y_m.to_numpy()
    c, s = np.cos(B.heading_rad.to_numpy()), np.sin(B.heading_rad.to_numpy())
    row["position_end_m"] = np.hypot(dx[-1], dy[-1])
    row["along_end_m"] = (dx * c + dy * s)[-1]
    row["left_end_m"] = (-dx * s + dy * c)[-1]
    row["position_rms_m"] = np.sqrt(np.mean(dx * dx + dy * dy))
    row["heading_end_deg"] = np.degrees(A.heading_rad.iloc[-1] - B.heading_rad.iloc[-1])
    return row


def series(b, a, k):
    keys = OPEN[1:] + EXTRA_COLS
    z = pd.concat(
        [b[["time_s"]], b[keys].add_prefix("bob_"), a[keys + ["rack_demand_deg", "ffb"]].add_prefix("ac_")],
        axis=1,
    ).copy()
    z.insert(1, "scored", (z.index < k).astype(int))
    c, s = np.cos(b.heading_rad), np.sin(b.heading_rad)
    z["ac_minus_bob_along_m"] = (a.s_m - b.s_m) * c + (a.y_m - b.y_m) * s
    z["ac_minus_bob_left_m"] = -(a.s_m - b.s_m) * s + (a.y_m - b.y_m) * c
    return z


def execute(partial=False):
    observations = []
    states = []
    snap = []
    events = []
    longer = []
    timing_rows = []
    sources = []
    errors = []
    ranges = []
    available = [n for n in scenarios() + LONG if (AC / (n + ".npz")).exists()]
    if not partial:
        assert set(available) == set(scenarios() + LONG), set(scenarios() + LONG) - set(available)
    for n in available:
        b, a, x, err = read_pair(n)
        k = min(stop(a), stop(b))
        observations.append(metrics(n, b, a, k, errors))
        if partial is not True:
            save(series(b, a, k), DATA / (n + ".csv"))
        sources.append(
            dict(
                case=n,
                ac_frames=len(x),
                bob_frames=len(b),
                aligned_frames=len(a),
                scored_frames=k,
                target_duration_s=plan(n)[1],
                end_bob_s=b.time_s.iloc[-1],
                end_ac_s=x.time_s.iloc[-1],
                score_end_s=a.time_s.iloc[k - 1],
                max_command_deg=err.hand_deg,
                max_gas_error=err.gas,
                max_brake_error=err.brake,
                entry_delta_mps=a.speed_mps.iloc[0] - b.speed_mps.iloc[0],
                max_time_error_s=max(abs(a.time_s - b.time_s)),
            )
        )
        for model, q in [("BobSim", b), ("AC", a)]:
            t = timing(n, q, model)
            if t:
                timing_rows.append(t)
            w = q.iloc[:k]
            ranges.append(
                dict(
                    case=n,
                    model=model,
                    n=k,
                    min_Fz_N=w.min_load_N.min(),
                    max_Fz_N=w.max_load_N.max(),
                    max_abs_alpha_deg=w.max_abs_alpha_deg.max(),
                    min_kappa=wheels(w, "kappa").min(),
                    max_kappa=wheels(w, "kappa").max(),
                    pct_any_load_out=100 * np.mean(w.out_Fz_N > 0),
                    pct_any_ia_out=100 * np.mean(w.out_ia_deg > 0),
                    pct_any_slip_out=100 * np.mean(w.out_slip > 0),
                    pct_all_within=100 * np.mean((w.out_Fz_N + w.out_ia_deg + w.out_slip) == 0),
                )
            )
        if n.startswith(("drive", "corner", "brk", "edge", "long")):
            s = direction(n)
            base = ("edgehold_" if n.startswith("edge") else "corner_") + n[-1]
            if base not in available:
                continue
            ref = bob_input(base)
            acbase = ac_input(base)
            # Event clocks each use that simulator's own valid window, not the paired cutoff.
            n0 = len(events)
            for model, d, z in [("BobSim", b, ref), ("AC", x, acbase)]:
                row = pickup(d, n, model, z if n not in LONG else None)
                if n in LONG:
                    row["pedal_pct"] = float(n[4:-2])
                    row["full_window"] = int(row["last_s"] >= 5.94 - 1.0e-7)
                    row["censored_no5"] = int(not row["hit5"] and not row["full_window"])
                    longer.append(row)
                else:
                    events.append(row)
            if n in LONG:
                continue
            pair = events[n0:]
            tfirst = min([b.time_s.iloc[k - 1]] + [r["t5_s"] for r in pair if r["hit5"]])
            t0 = 2.70 if n.startswith("edge") else 1.92
            times = {
                "initial": t0,
                "plus_360ms": t0 + 0.36,
                "plus_600ms": t0 + 0.6,
                "first5_or_end": tfirst,
            }
            for mark, t in times.items():
                if t > b.time_s.iloc[k - 1] + 1.0e-7:
                    continue
                j = int(np.argmin(abs(b.time_s.to_numpy() - t)))
                for model, q in [("BobSim", b), ("AC", a)]:
                    snap.append(snapshot(q, n, model, t, mark))
                    states.append(
                        dict(
                            case=n, mark=mark, model=model, side=s, **q.iloc[j][OPEN + EXTRA_COLS].to_dict()
                        )
                    )
    df = pd.DataFrame(observations)
    ev = pd.DataFrame(events)
    for z in (df, ev):
        assert len(z)
    g = bracket(ev)
    print("Recorded", len(df), "cases. Generic RMS ranges")
    print(
        df[df.family == "standard"][
            ["case", "lat_g_rms", "yaw_dps_rms", "beta_deg_rms", "Fz_N_rms", "position_end_m"]
        ]
        .round(5)
        .to_string(index=False)
    )
    print(g[g.degrees == 5].to_string(index=False))
    print("5-deg censored", ev[ev.censored_no5 == 1].case.values)
    if partial is True:
        return
    save(df, "errors")
    save(errors, "errors_by_channel")
    save(sources, "synchronization")
    save(timing_rows, "timing")
    save(ranges, "tire_domain")
    save(events, "events")
    save(g, "thresholds")
    save(longer, "long_events")
    save(snap, "snapshots")
    save(states, "power_states")
    # Verifiability. The first 5 deg crossing needs actual outward movement, yaw growth,
    # and an earlier in-range sample. The marker is descriptive, not a universal threshold.
    hit = ev[ev.hit5.eq(1)]
    assert (hit.out_rate5_dps > 0).all()
    print("Minimum 5-deg yaw excess over matched hold (%)", hit.yaw5_above_hold_pct.min())
    for (model, s), u in ev[ev.case.str.startswith("drive")].groupby(["model", "side"]):
        # A run leaving the kappa range before 5 degrees is unknown, never a failed crossing.
        cut = u.loc[u.censored_no5.eq(1), "pedal_pct"]
        if len(cut):
            assert cut.min() > u.loc[u.hit5.eq(1), "pedal_pct"].min()
    assert g[g.degrees == 5].monotone_tested.eq(1).all()
    assert pd.DataFrame(ranges).pct_any_slip_out.max() == 0


if __name__ == "__main__":
    execute("draft" if "--draft" in sys.argv else "--partial" in sys.argv)
