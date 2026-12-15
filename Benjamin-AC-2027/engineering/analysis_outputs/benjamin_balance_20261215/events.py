"""Predeclared finite manoeuvre markers, with independent censoring and threshold sensitivity."""

import numpy as np
import pandas as pd
from samples import direction


def first(mask):
    j = np.flatnonzero(np.asarray(mask))
    return int(j[0]) if j.size else len(mask)


def at(t, y, x):
    return np.interp(x, t, y)


def crossing(t, y, z, start=0.0):
    # Interpolate only within two points enclosing an actual crossing.
    t = np.asarray(t)
    y = np.asarray(y)
    i = first((y >= z) & (t >= start))
    if i >= len(t):
        return np.nan
    if i == 0 or y[i - 1] >= z:
        return t[i]
    return t[i - 1] + (t[i] - t[i - 1]) * (z - y[i - 1]) / (y[i] - y[i - 1])


def stop(d):
    # Preserve low-load and inclination excursions as flagged extrapolations.
    # Stop pointwise comparison before high-slip fade or deep spin.
    return first((d.out_slip > 0) | (abs(d.beta_deg) >= 8.0))


def time_of(d, condition):
    n = first(condition)
    return d.time_s.iloc[n] if n < len(d) else np.nan


def pickup(q, name, model, baseline=None):
    s = direction(name)
    assert s in (1, -1)
    edge = name.startswith("edge")
    t0 = 2.70 if edge else 1.92
    u = q.iloc[: stop(q)].copy()
    v = u[u.time_s >= t0 - 1.0e-8]
    assert len(v) > 1
    t = v.time_s.to_numpy()
    slip = -s * v.beta_deg.to_numpy()
    yaw = s * v.yaw_dps.to_numpy()
    i = "RL" if s == 1 else "RR"
    record = dict(
        case=name,
        model=model,
        side=s,
        pedal_pct=float(name[5:-2]) if name.startswith("drive") else 100 * v.gas.iloc[-1],
        input_s=t0,
        entry_mps=v.speed_mps.iloc[0],
        entry_lat_g=s * v.lat_g.iloc[0],
        entry_beta_out_deg=slip[0],
        entry_yaw_dps=yaw[0],
        last_s=t[-1],
        max_out_deg=slip.max(),
        end_out_deg=slip[-1],
        peak_yaw_dps=max(yaw),
        peak_lat_g=max(s * v.lat_g),
        min_lat_g=min(s * v.lat_g),
        peak_yaw_gain_dps=max(yaw) - yaw[0],
        end_yaw_dps=yaw[-1],
        first_out_Fz_s=time_of(q, q.out_Fz_N > 0),
        first_out_incl_s=time_of(q, q.out_ia_deg > 0),
        first_out_slip_s=time_of(q, q.out_slip > 0),
        first_beta8_s=time_of(q, abs(q.beta_deg) >= 8),
        full_window=int(t[-1] >= 3.48 - 1.0e-7 if not edge else t[-1] >= 4.08 - 1.0e-7),
        end_speed_mps=v.speed_mps.iloc[-1],
        end_lat_g=s * v.lat_g.iloc[-1],
    )
    for z in [3, 5, 7]:
        event = crossing(t, slip, z)
        record["t%d_s" % z] = event
        record["dt%d_s" % z] = event - t0
    event = record["t5_s"]
    record["hit5"] = int(np.isfinite(event))
    record["censored_no5"] = int(not record["hit5"] and not record["full_window"])
    if baseline is not None:
        r0 = s * at(baseline.time_s, baseline.yaw_dps, t)
        record["peak_delta_yaw_vs_hold_dps"] = np.max(yaw - r0)
        record["min_delta_yaw_vs_hold_dps"] = np.min(yaw - r0)
        record["end_delta_yaw_vs_hold_dps"] = yaw[-1] - r0[-1]
        record["peak_delta_slip_vs_hold_deg"] = np.max(slip + s * at(baseline.time_s, baseline.beta_deg, t))
        if np.isfinite(event):
            record["yaw5_hold_dps"] = at(t, r0, event)
            record["yaw5_above_hold_pct"] = 100 * (at(t, yaw, event) / record["yaw5_hold_dps"] - 1.0)
    if np.isfinite(event):
        record.update(
            yaw5_dps=at(t, yaw, event),
            out_rate5_dps=(5 - at(t, slip, event - 0.06)) / 0.06,
            yaw_accel5_dps2=(at(t, yaw, event) - at(t, yaw, event - 0.06)) / 0.06,
            lat5_g=s * at(t, v.lat_g, event),
            speed5_mps=at(t, v.speed_mps, event),
            front5_alpha_deg=s * at(t, v.front_alpha_deg, event),
            rear5_alpha_deg=s * at(t, v.rear_alpha_deg, event),
            rear5_max_kappa=at(t, v.peak_rear_kappa, event),
            inside5_rear_kappa=at(t, v[i + "_kappa"], event),
            min5_load_N=at(t, v.min_load_N, event),
            rear5_Fz_N=at(t, v.rear_Fz_N, event),
        )
    return record


def snapshot(q, n, model, t, condition):
    s = direction(n)
    i = "RL" if s == 1 else "RR"
    o = "RR" if s == 1 else "RL"
    assert q.time_s.min() <= t <= q.time_s.max() + 1.0e-8

    def get(k):
        return at(q.time_s, q[k], t)

    rec = dict(
        case=n,
        model=model,
        side=s,
        mark=condition,
        time_s=t,
        elapsed_s=t - (2.70 if n.startswith("edge") else 1.92),
        signed_yaw_dps=s * get("yaw_dps"),
        beta_out_deg=-s * get("beta_deg"),
        speed_mps=get("speed_mps"),
        signed_lat_g=s * get("lat_g"),
        drive_Nm=get("torque_Nm"),
        inside_rear_kappa=get(i + "_kappa"),
        outside_rear_kappa=get(o + "_kappa"),
        inside_rear_Fz_N=get(i + "_Fz_N"),
        outside_rear_Fz_N=get(o + "_Fz_N"),
        rear_Fz_N=get("rear_Fz_N"),
        front_Fz_N=get("front_Fz_N"),
        min_load_N=get("min_load_N"),
        signed_front_Fy_N=s * get("front_Fy_N"),
        signed_rear_Fy_N=s * get("rear_Fy_N"),
        signed_front_alpha_deg=s * get("front_alpha_deg"),
        signed_rear_alpha_deg=s * get("rear_alpha_deg"),
        inside_rear_Fx_N=get(i + "_Fx_N"),
        outside_rear_Fx_N=get(o + "_Fx_N"),
        signed_inside_rear_Fy_N=s * get(i + "_Fy_N"),
        signed_outside_rear_Fy_N=s * get(o + "_Fy_N"),
    )
    return rec


def bracket(events):
    rows = []
    for (model, s), g in events[events.case.str.startswith("drive")].groupby(["model", "side"]):
        q = g.sort_values("pedal_pct")
        for value in [3, 5, 7]:
            hit = q["t%d_s" % value].notna()
            no = q[~hit & q.full_window.eq(1)]
            yes = q[hit]
            rows.append(
                dict(
                    model=model,
                    side=s,
                    degrees=value,
                    highest_full_no_cross_pct=no.pedal_pct.max(),
                    lowest_cross_pct=yes.pedal_pct.min(),
                    count_hit=len(yes),
                    count_no=len(no),
                    censored=int(len(q) - len(yes) - len(no)),
                    monotone_tested=int(yes.empty or no.empty or yes.pedal_pct.min() > no.pedal_pct.max()),
                )
            )
    return pd.DataFrame(rows)


def timing(n, q, model):
    t = q.time_s
    d = dict(case=n, model=model)
    if n == "step":
        for k, label in [("yaw_dps", "yaw"), ("lat_g", "ay")]:
            y = q[k]
            y0 = y[t < 0.24].median()
            xf = y[t > 1.84].mean()
            d[label + "_end"] = xf
            d[label + "_peak"] = y.max()
            d[label + "_overshoot_pct"] = 100 * ((y.max() - y0) / (xf - y0) - 1)
            d[label + "_peak_s"] = t.iloc[np.argmax(y)]
            for z in [0.1, 0.5, 0.9]:
                d[label + "_t%d_ms" % (z * 100)] = (crossing(t, y, (xf - y0) * z + y0, 0.27) - 0.27) * 1000
            d[label + "_rise_ms"] = d[label + "_t90_ms"] - d[label + "_t10_ms"]
    elif n == "slalom":
        # Two cycles on the steady, full-amplitude part of the commanded slalom.
        seg = (t >= 0.96) & (t < 0.96 + 2 / 0.78)
        w = 2 * np.pi * 0.78
        v = t[seg]
        x = np.stack([np.sin(w * v), np.cos(w * v), np.ones(len(v)), v - v.mean()], axis=1)
        for name in ["hand_deg", "yaw_dps", "lat_g", "roll_deg", "beta_deg"]:
            a, b, *_ = np.linalg.lstsq(x, q.loc[seg, name], rcond=None)[0]
            amp = np.hypot(a, b)
            phase = np.arctan2(b, a)
            if name == "hand_deg":
                p0 = phase
            d[name + "_amp"] = amp
            d[name + "_lag_ms"] = np.angle(np.exp(1j * (p0 - phase))) / w * 1000
        d["yaw_gain_per_s"] = d["yaw_dps_amp"] / d["hand_deg_amp"]
    elif n in ["rolling", "brake"]:
        s = 1 if n == "rolling" else -1
        start = 0.24 if s == 1 else 0.2
        target = 25 if s == 1 else 10
        end = crossing(t, s * q.speed_mps, s * target, start)
        dist = np.r_[0, np.cumsum(0.5 * (q.speed_mps.values[1:] + q.speed_mps.values[:-1]) * np.diff(t))]
        d.update(
            delta_t_s=end - start,
            dist_m=at(t, dist, end) - at(t, dist, start),
            peak_absolute_ax_g=max(s * q.acc_g),
            final_mps=q.speed_mps.iloc[-1],
        )
    elif n == "coast":
        d.update(final_mps=q.speed_mps.iloc[-1])
    else:
        return None
    return d
