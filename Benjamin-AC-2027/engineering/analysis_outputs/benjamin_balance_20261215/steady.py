"""Independent steering stations. Positive road-wheel excess gradient indicates understeer."""

import numpy as np
import pandas as pd
from samples import AC, LR, G, V, H, COMMON, EXTRA_COLS, save, bob_curves, station

KEY = ["v", "side", "h"]
META = [
    "model",
    "group",
    "v",
    "side",
    "h",
    "trial",
    "station",
    "lat_g_sd",
    "speed_mps_sd",
    "tail_shift_g",
    "head_to_tail_g",
    "count",
    "residual",
]


def signed_axis(q):
    s = q.side
    q = q.copy()
    q["u"] = q.hand_deg * s
    q["g"] = q.lat_g * s
    q["excess"] = q.excess_deg * s
    q["measured"] = (q.front_angle_deg - q.geom_deg) * s
    q["atan"] = (q.front_angle_deg - np.degrees(np.arctan(LR * q.yaw_rps / q.speed_mps))) * s
    q["radius"] = q.speed_mps / q.yaw_rps.abs().clip(lower=1.0e-6)
    return q


def z_diagnostic(b):
    # In 14DOF the sprung body's z equation is in body axes. The hubs' vertical
    # coordinates are referenced to static load. Link forces cancel in the sum.
    r, p, y = np.radians(b[["roll_deg", "pitch_deg", "beta_deg"]].values.T)
    vertical = -(np.sin(y) * np.sin(p) * np.cos(r) + np.cos(y) * np.sin(r)) * b.yaw_rps * b.speed_mps
    expected = (V["mass"] - V["sprung"]) * G + V["sprung"] * (G * np.cos(r) * np.cos(p) + vertical)
    err = b.total_Fz_N - expected
    assert abs(err).max() < 0.005, abs(err).max()
    return err


def summary(allq, paired=True):
    peaks = []
    gradients = []
    for (model, v, s), q in signed_axis(allq).groupby(["model", "v", "side"]):
        q = q.sort_values("u").reset_index(drop=True)
        p = int(q.g.argmax())
        peak = q.iloc[p]
        assert 0 < p < len(q) - 1
        flat = q[q.g >= peak.g * 0.995]
        f = "FR" if s == 1 else "FL"
        r = "RR" if s == 1 else "RL"
        d = dict(model=model, v=v, side=s)
        peaks.append(
            dict(
                **d,
                peak_g=peak.g,
                hand_abs_deg=peak.u,
                band_min_deg=flat.h.abs().min(),
                band_max_deg=flat.h.abs().max(),
                peak_radius_m=peak.radius,
                yaw_dps=s * peak.yaw_dps,
                side_out_deg=-s * peak.beta_deg,
                roll_deg=s * peak.roll_deg,
                front_alpha_deg=peak.front_alpha_deg * s,
                rear_alpha_deg=peak.rear_alpha_deg * s,
                outside_front_alpha_deg=peak[f + "_alpha_deg"] * s,
                outside_rear_alpha_deg=peak[r + "_alpha_deg"] * s,
                front_Fz_N=peak.front_Fz_N,
                rear_Fz_N=peak.rear_Fz_N,
                total_Fz_N=peak.total_Fz_N,
                min_Fz_N=peak.min_load_N,
                max_Fz_N=peak.max_load_N,
                IA_out=int(peak.out_ia_deg),
                Fz_out=int(peak.out_Fz_N),
                slip_out=int(peak.out_slip),
                first_load_out_h=(abs(q.loc[q.out_Fz_N > 0, "h"]).min()),
                first_load_out_g=(q.loc[q.out_Fz_N > 0, "g"].iloc[0] if (q.out_Fz_N > 0).any() else np.nan),
                high_hand_abs_deg=q.u.iloc[-1],
                high_g=q.g.iloc[-1],
                high_radius_m=q.radius.iloc[-1],
                fall_g=peak.g - q.g.iloc[-1],
                sd_at_peak_g=peak.get("lat_g_sd", np.nan),
            )
        )
        if not paired:
            continue
        rising = q.iloc[: p + 1]
        # Piecewise-linear interpolation only between the same tested handwheel stations.
        # The small ripple close to the peak never participates in these secants.
        for lo, hi in [(0.4, 0.8), (0.85, 1.1), (1.1, 1.17)]:
            assert rising.g.min() <= lo and rising.g.max() >= hi
            stop = int(np.argmax(rising.g.values >= hi)) + 1
            z = rising.iloc[:stop]
            assert (np.diff(z.g) > 0).all()

            def slope(key):
                y0, y1 = np.interp([lo, hi], z.g, z[key])
                return (y1 - y0) / (hi - lo)

            gradients.append(
                dict(
                    **d,
                    from_g=lo,
                    to_g=hi,
                    K_deg_per_g=slope("excess"),
                    wheel_K_deg_per_g=slope("measured"),
                    atan_K_deg_per_g=slope("atan"),
                    hand_slope_deg_per_g=slope("u"),
                )
            )
    return pd.DataFrame(peaks), pd.DataFrame(gradients)


def run(partial=False):
    b = bob_curves()
    err = z_diagnostic(b)
    files = sorted(AC.glob("curve_*.npz"))
    if partial:
        files = [f for f in files if f.stem.startswith("curve_16_")]
    a = station(files)
    assert len(a) == (48 if partial else 144)
    assert not a[KEY].duplicated().any()
    assert all(set(q.h * s) == set(H[v]) for (v, s), q in a.groupby(["v", "side"]))
    bmatch = a[KEY].merge(b, on=KEY, how="left", validate="1:1")
    assert bmatch[COMMON].notna().all().all()
    allq = pd.concat([bmatch, a], ignore_index=True).sort_values(["v", "side", "model", "h"])
    peaks, k = summary(allq)
    other, _ = summary(b, paired=False)
    print("Max error in BobSim vertical identity", abs(err).max())
    print(
        peaks[
            [
                "model",
                "v",
                "side",
                "peak_g",
                "hand_abs_deg",
                "band_min_deg",
                "band_max_deg",
                "high_g",
                "min_Fz_N",
                "total_Fz_N",
                "IA_out",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    print(
        k.pivot(index=["v", "side", "model"], columns="from_g", values="K_deg_per_g").round(3).to_string()
    )
    print(
        "AC speed error, g scatter, tail delta",
        abs(a.speed_mps - a.v).max(),
        a.lat_g_sd.max(),
        abs(a.tail_shift_g).max(),
    )
    if partial:
        return
    save(allq[META + COMMON + EXTRA_COLS], "steady")
    save(peaks, "limits")
    save(k, "gradients")
    save(other, "dense_bob_peaks")
    save(b[KEY + ["residual"] + COMMON + EXTRA_COLS].assign(normal_balance_error_N=err), "dense_bob")
    stats = []
    for (v, s), q in allq.groupby(["v", "side"]):
        sim = q[q.model == "AC"].sort_values("h").set_index("h")
        ref = q[q.model == "BobSim"].sort_values("h").set_index("h")
        e = sim[COMMON + EXTRA_COLS] - ref[COMMON + EXTRA_COLS]
        for key in [
            "lat_g",
            "yaw_dps",
            "beta_deg",
            "roll_deg",
            "front_angle_deg",
            "total_Fz_N",
            "front_Fz_N",
            "rear_Fz_N",
            "front_alpha_deg",
            "rear_alpha_deg",
        ]:
            stats.append(
                dict(
                    v=v,
                    side=s,
                    channel=key,
                    n=len(e),
                    bias=e[key].mean(),
                    mae=abs(e[key]).mean(),
                    rms=np.sqrt(np.mean(e[key] ** 2)),
                    max_abs=abs(e[key]).max(),
                )
            )
    save(stats, "steady_errors")
    source = peaks[peaks.model == "BobSim"].set_index(["v", "side"])
    n = other.set_index(["v", "side"])
    assert (source.peak_g - n.peak_g).abs().max() < 1.0e-6
    assert (source.hand_abs_deg - n.hand_abs_deg).abs().max() < 0.001
    assert (peaks.fall_g > 0).all() and (k.K_deg_per_g > 0).all()


if __name__ == "__main__":
    import sys

    run("--partial" in sys.argv)
