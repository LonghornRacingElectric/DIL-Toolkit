"""Diagnostic comparisons only. No results from these tests are pooled with baseline manoeuvres."""

import sys
import numpy as np
import pandas as pd
from samples import (
    AC,
    BOB,
    RESULT,
    COMMON,
    EXTRA_COLS,
    BASE,
    SYMM,
    save,
    derive,
    station,
    bob_curves,
    ac_input,
    bob_input,
    read_pair,
    direction,
)
from experiment import VERIFY
from compare import metrics
from events import pickup, stop, crossing
from steady import KEY


def t5(d, n):
    if not n.startswith(("drive", "edgepower", "long", "pulse")):
        return np.nan
    u = d.iloc[: stop(d)]
    return crossing(u.time_s, -direction(n) * u.beta_deg, 5.0, 1.92 if not n.startswith("edge") else 2.70)


def check_pair(x, y, n, group):
    m = min(len(x), len(y), stop(x), stop(y))
    assert np.max(abs(x.time_s.iloc[:m].values - y.time_s.iloc[:m].values)) < 1.0e-8
    res = metrics(n, x, y, m, None)
    res.update(group=group, base5_s=t5(x, n), check5_s=t5(y, n), score_end_s=x.time_s.iloc[m - 1])
    res["delta5_ms"] = 1000 * (res["check5_s"] - res["base5_s"])
    # Only count an observed crossing or a full, uncensored power-on window.
    from experiment import plan

    def outcome(d, t):
        if not n.startswith(("drive", "edgepower", "long", "pulse")):
            return np.nan
        if np.isfinite(t):
            return 1
        return 0 if d.time_s.iloc[stop(d) - 1] >= plan(n)[1] - 1.0e-7 else np.nan

    res["base5"] = outcome(x, res["base5_s"])
    res["check5"] = outcome(y, res["check5_s"])
    res["same_5deg_result"] = (
        int(res["base5"] == res["check5"]) if np.isfinite(res["base5"] + res["check5"]) else np.nan
    )
    return res


def numerical():
    rows = []
    for f in sorted((BOB / "independent" / "maneuvers").glob("*_transient_fine_rk.csv")):
        n = f.name.split("_transient")[0]
        rows.append(check_pair(bob_input(n), bob_input(n, "independent"), n, "BobSim DOP853 vs BDF"))
    d = save(rows, "integrator")
    print(
        "Numerical checks",
        len(d),
        "largest differences",
        d[["yaw_dps_rms", "beta_deg_rms", "lat_g_rms", "delta5_ms"]].abs().max().to_dict(),
    )
    assert (
        d.same_5deg_result.notna().any()
        and (d.same_5deg_result.dropna() == 1).all()
        and d.beta_deg_rms.max() < 0.01
        and d.yaw_dps_rms.max() < 0.05
    )
    k = bob_curves("kin")
    b = bob_curves()
    check = k[KEY].merge(b, on=KEY, validate="1:1")
    deltas = k[COMMON] - check[COMMON]
    dd = pd.DataFrame(
        [
            dict(channel=c, max_abs=abs(deltas[c]).max(), rms=np.sqrt((deltas[c] ** 2).mean()))
            for c in COMMON
        ]
    )
    print("Kinematics, largest g change", abs(deltas.lat_g).max())
    save(dd, "rack_grid")


def repeated():
    rows = []
    for g, keys in [("repeat", BASE), ("verify1", VERIFY), ("verify2", VERIFY)]:
        for n in keys:
            y = ac_input(n, g)
            x = ac_input(n)
            # Score on the full 3 ms AC clock for AC vs AC repeats.
            rows.append(check_pair(x, y, n, g))
    q = save(rows, "repeats")
    print(
        "AC repeated",
        len(q),
        "switched events",
        (q.same_5deg_result == 0).sum(),
        "Max RMS & t5",
        q[["yaw_dps_rms", "beta_deg_rms", "lat_g_rms", "delta5_ms"]].abs().max().to_dict(),
    )


def diagnostics():
    rows = []
    for g, keys in [("mirror", SYMM), ("off", BASE)]:
        for n in keys:
            b, a, ac, _ = read_pair(n, g)
            rows.append(check_pair(b, a, n, g))
            if g == "off":
                b, a, ac, _ = read_pair(n)
                rows.append(check_pair(b, a, n, "normal"))
    q = save(rows, "control_inputs")
    print(
        q[q.case.isin(["step", "slalom", "ramp_L", "ramp_R", "drive35_L", "drive30_R"])][
            ["case", "group", "yaw_dps_rms", "lat_g_rms", "base5_s", "check5_s"]
        ]
        .round(4)
        .to_string(index=False)
    )
    for g in ["mirror", "off"]:
        events = []
        for n in SYMM if g == "mirror" else BASE:
            if n.startswith("drive") or n.startswith("edgepower"):
                for m, y in [("AC", ac_input(n, g)), ("BobSim", bob_input(n, g))]:
                    events.append(pickup(y, n, m))
        save(events, g + "_events")


def controlled_curves():
    b = bob_curves()
    frames = []
    paired = []
    for g in ("curve", "mirrorhold", "reversehold", "offhold"):
        a = station(sorted(AC.glob(g + "_16_*.npz")))
        assert len(a) == (48 if g == "curve" else 24)
        ref = bob_curves("mirror") if g == "mirrorhold" else b
        w = a[KEY].merge(ref, on=KEY, validate="1:1")
        assert len(a) == len(w)
        w["group"] = g
        subset = ["model", "group"] + KEY + COMMON + EXTRA_COLS
        frames.extend([a[subset], w[subset]])
        if g == "curve":
            base = a.copy()
        else:
            merged = a[KEY + ["lat_g", "beta_deg", "roll_deg", "lat_g_sd"]].merge(
                base, on=KEY, validate="1:1", suffixes=("_alt", "_base")
            )
            for row in merged.itertuples():
                paired.append(
                    dict(
                        group=g,
                        side=row.side,
                        h=row.h,
                        base_g=row.lat_g_base,
                        alternative_g=row.lat_g_alt,
                        delta_g=row.lat_g_alt - row.lat_g_base,
                        sd_g=row.lat_g_sd_alt,
                        delta_beta_deg=row.beta_deg_alt - row.beta_deg_base,
                        delta_roll_deg=row.roll_deg_alt - row.roll_deg_base,
                    )
                )
    data = save(pd.concat(frames, ignore_index=True), "control_holds")
    maxima = data.loc[abs(data.lat_g).groupby([data.model, data.group, data.side]).idxmax()]
    save(maxima, "control_peaks")
    p = save(paired, "control_hold_deltas")
    print("Absolute differences at matching h")
    print(p.groupby("group").delta_g.agg(lambda x: max(abs(x))).round(6))
    print(maxima[["model", "group", "side", "h", "lat_g"]].round(5).to_string(index=False))


def projection():
    path = BOB / "projection"
    rows = []
    for f in sorted(path.glob("trim_*_*.csv")):
        d = pd.read_csv(f)
        d["total_Fz_N"] = d.filter(regex="_Fz_N$").sum(axis=1)
        r = d.loc[abs(d.lat_g).idxmax()]
        rows.append(
            dict(
                v=int(r.speed_mps),
                side=int(r.side),
                diag_peak_g=abs(r.lat_g),
                diag_h_abs=abs(r.hand_deg),
                diag_load_N=r.total_Fz_N,
            )
        )
    p = pd.DataFrame(rows)
    l = pd.read_csv(RESULT / "limits.csv")
    for name in ("AC", "BobSim"):
        q = l[l.model == name][["v", "side", "peak_g", "total_Fz_N"]].rename(
            columns={"peak_g": name + "_peak_g", "total_Fz_N": name + "_Fz_N"}
        )
        p = p.merge(q, on=["v", "side"], validate="1:1")
    print("Projection check")
    print(p[["v", "side", "BobSim_peak_g", "AC_peak_g", "diag_peak_g"]].round(4).to_string(index=False))
    save(p, "projection_peaks")
    trial = []
    changes = []
    for f in sorted((path / "maneuvers").glob("*.csv")):
        n = f.name.split("_transient")[0]
        z = derive(pd.read_csv(f))
        d = bob_input(n)
        if n.startswith(("drive", "edgepower")):
            for model, u in [("BobSim", d), ("Projection cancelled", z)]:
                trial.append(pickup(u, n, model))
        changes.append(check_pair(d, z, n, "Projection cancelled vs BobSim"))
    t = save(trial, "projection_events")
    save(changes, "projection_transient")
    for (name, s), u in t[t.case.str.startswith("drive")].groupby(["model", "side"]):
        print(
            name,
            s,
            "latest non-hit, earliest hit",
            u.loc[u.full_window.eq(1) & u.hit5.eq(0), "pedal_pct"].max(),
            u.loc[u.hit5.eq(1), "pedal_pct"].min(),
        )


if __name__ == "__main__":
    for what in sys.argv[1:] or ["numerical", "repeated", "diagnostics", "controlled_curves", "projection"]:
        {
            "numerical": numerical,
            "repeated": repeated,
            "diagnostics": diagnostics,
            "controlled_curves": controlled_curves,
            "projection": projection,
        }[what]()
