"""Road-normal force balances from the sealed AC recordings and instrumented BobSim reruns."""

from pathlib import Path
import os, sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "benjamin_balance_20261215"
CAUSE = ROOT.parent / "benjamin_power_cause_20261215"
CAR = ROOT.parents[1] / "Benjamin-AC-2027"
OUT = ROOT / "results"
RAW = ROOT / "raw"
sys.path[:0] = [str(BASE), str(CAUSE)]
os.environ["BB_WK"] = str(CAR)
from samples import V, G, CORNERS, ac_input, bob_input
from events import stop
from cases import PRIMARY

M = V["mass"]
MS = V["sprung"]
MU = np.repeat([V[a]["unsprung"]["mass_kg"] for a in ["front", "rear"]], 2)
assert abs(MS + sum(MU) - M) < 1.0e-8
W = M * G
FR = V["front_fraction"]
WB = V["wb"]
TF, TR = V["front"]["track"], V["rear"]["track"]
assert np.isclose(FR * WB, V["cg"][0] + WB)
EXTRA = ["coast", "corner_L", "corner_R", "brake", "rolling", "slalom", "ramp_L", "ramp_R"]


def save(rows, name):
    d = pd.DataFrame(rows)
    d.to_csv(OUT / (name + ".csv"), index=False, float_format="%.12g")
    return d


def integrand(y):
    return (y[0] * 0.5 + y[-1] * 0.5 + sum(y[1:-1])) / (len(y) - 1)


def ac_xyz(x):
    # World vertical in AC is the second component. The body pose is at the sprung CG.
    z = x[:, 17] * MS + x[:, [53, 83, 113, 143]] @ MU
    p = (
        MS * (x[:, 19] * x[:, 35] + x[:, 20] * x[:, 29] + x[:, 21] * x[:, 32])
        + x[:, [62, 92, 122, 152]] @ MU
    )
    n = x[:, [43, 73, 103, 133]]
    return z, p, n


def weak(z, f, t):
    # Integrate the acceleration by parts twice. sin^4 and its first derivative vanish at the endpoints.
    w = np.pi / t
    T = np.linspace(0, t, len(z))
    weight = np.sin(w * T) ** 4
    dd = 2 * w * w * (np.cos(2 * w * T) - np.cos(4 * w * T))
    assert abs(0.5 * T**2 @ dd / weight.sum() - 1) < 3.0e-5
    return (weight @ f - (z - z.mean()) @ dd) / weight.sum()


def load_balance(z, p, n, extra, dt):
    t = (len(z) - 1) * dt
    nf = n.sum(axis=1)
    assert len(nf) > 40 and np.min(n) > 0
    expected = (p[-1] - p[0]) / t
    low, high = sorted([np.mean(nf[:-1] + extra[:-1]), np.mean(nf[1:] + extra[1:])])
    delta = integrand(nf) - W - expected
    c = integrand(extra)
    return dict(
        duration_s=t,
        Fz_N=integrand(nf),
        front_N=integrand(n[:, :2].sum(axis=1)),
        rear_N=integrand(n[:, 2:].sum(axis=1)),
        raw_minus_weight_N=integrand(nf) - W,
        dPz_dt_N=expected,
        mean_force_error_N=delta,
        mean_script_force_N=c,
        max_abs_script_force_N=float(max(abs(extra))),
        with_script_N=delta + c,
        impulse_stagger_width_N=high - low,
        weak_error_N=weak(z, nf - W, t),
        weak_with_script_N=weak(z, nf - W + extra, t),
        max_min_heave_mm=np.ptp(z) * 1000 / M,
        min_load_N=n.min(),
        max_load_N=n.max(),
    )


def stationary():
    z = np.load(CAR / "results/runs/final/compliance.npz", allow_pickle=False)
    x = z["x"].astype(float)
    rows = []
    for lo, hi in [(0, 0.20), (1.1, 1.56), (2.55, 3.10), (4.18, 5.04)]:
        y = x[(x[:, 1] >= lo) & (x[:, 1] < hi)]
        assert not y[:, [13, 14, 27]].any() and abs(y[:, 12]).max() < 1e-8
        assert np.max(np.abs(y[:, 8])) < 0.002
        zz, p, n = ac_xyz(y)
        f = n.mean(axis=0)
        rows.append(
            dict(
                start_s=lo,
                end_s=hi,
                ticks=len(y),
                avg_speed_mps=y[:, 8].mean() / 3.6,
                normal_N=sum(f),
                front_N=sum(f[:2]),
                rear_N=sum(f[2:]),
                error_total_N=sum(f) - W,
                error_rear_N=sum(f[2:]) - W * (1 - FR),
                rear_percent=100 * sum(f[2:]) / sum(f),
                max_abs_tangential_N=abs(y[:, [44, 45, 74, 75, 104, 105, 134, 135]]).max(),
                **{k + "_N": f[i] for i, k in enumerate(CORNERS)},
            )
        )
    df = save(rows, "parked_ac")
    print(
        "Stationary",
        df[["start_s", "front_N", "rear_N", "error_total_N", "error_rear_N"]]
        .round(4)
        .to_string(index=False),
    )
    assert df.error_rear_N.abs().max() < 0.15


def ac_steady():
    rows = []
    for group in ["curve", "offhold", "reversehold"]:
        for file in sorted((BASE / "ac").glob(group + "_*.npz")):
            with np.load(file, allow_pickle=False) as q:
                assert int(q["mode"]) == int(group != "offhold") and not int(q["mirror"])
                x = q["x"].astype(float)
                for j, h in enumerate(q["hand"]):
                    end = float(q["delay"]) + (j + 1) * float(q["period"])
                    mask = (x[:, 1] > end - 0.68) & (x[:, 1] <= end)
                    a = x[mask]
                    assert len(a) in [226, 227]
                    assert abs(a[:, [65, 95, 125, 155]]).max() < 1.0e-5
                    assert max(abs(-120 * a[:, 6] - h)) < 0.0003
                    z, p, n = ac_xyz(a)
                    force = n.sum(axis=1)
                    up = a[:, 12]
                    yaw = a[:, 22] * a[:, 35] + a[:, 23] * a[:, 29] + a[:, 24] * a[:, 32]
                    mean_g = np.mean(yaw * a[:, 8] / 3.6 / G)
                    impulse = (p[-1] - p[0]) / ((len(a) - 1) * 0.003)
                    rows.append(
                        dict(
                            group=group,
                            case=file.stem,
                            station=j + 1,
                            v=float(q["v"]),
                            h=h,
                            side=np.sign(h),
                            lat_g=mean_g,
                            ticks=len(a),
                            normal_N=force.mean(),
                            sum_sd_N=force.std(),
                            dPz_dt_N=impulse,
                            z_span_mm=1000 * np.ptp(z) / M,
                            normal_minus_weight_N=force.mean() - W,
                            script_N=up.mean(),
                            physical_residual_N=integrand(force) - W - impulse,
                            with_script_N=integrand(force + up) - W - impulse,
                            weak_error_N=weak(z, force - W, (len(a) - 1) * 0.003),
                            max_tangential_term_N=max(a[:, 10]),
                            rear_N=n[:, 2:].sum(axis=1).mean(),
                            **{w + "_N": n[:, k].mean() for k, w in enumerate(CORNERS)},
                        )
                    )
    df = save(rows, "ac_steady")
    old = pd.read_csv(BASE / "results/steady.csv").query("model=='AC'").set_index(["v", "h"]).sort_index()
    new = df[df.group == "curve"].set_index(["v", "h"]).sort_index()
    assert new.index.equals(old.index) and len(old) == 144
    assert (new.normal_N - old.total_Fz_N).abs().max() < 1.0e-4
    assert (new.lat_g - old.lat_g).abs().max() < 1.0e-5
    print(
        df.groupby("group")
        .agg(
            cases=("h", "size"),
            low=("normal_N", "min"),
            high=("normal_N", "max"),
            min_corr=("script_N", "min"),
            max_corr=("script_N", "max"),
        )
        .round(4)
    )
    return df


def comparison(a):
    b = pd.read_csv(OUT / "bob_steady.csv")
    s = a[a.group == "curve"].merge(
        b, on=["v", "h", "side"], how="inner", validate="one_to_one", suffixes=("_ac", "_bob")
    )
    assert len(s) == 144
    s["bob_delta_N"] = s.mf_sum_N - W
    s["ac_delta_N"] = s.normal_N_ac - W
    for who in ["ac", "bob"]:
        vals = s[[w + "_N_" + who for w in CORNERS]].values
        s[who + "_load_in"] = (vals.min(axis=1) >= 197) & (vals.max(axis=1) <= 1207)
        s[who + "_rear_share_pct"] = s["rear_N_" + who] / s["normal_N_" + who] * 100
    s["loads_inside"] = s.bob_load_in & s.ac_load_in
    s["both_under_one_g"] = (s.lat_g_bob.abs() < 1) & (s.lat_g_ac.abs() < 1)
    save(s, "paired_steady")
    h = []
    for key, sub in [
        ("all", s),
        ("within_both_load_ranges", s[s.loads_inside]),
        ("both_below_1g", s[s.both_under_one_g]),
    ]:
        for who in ["ac", "bob"]:
            delta = sub[who + "_delta_N"]
            h.append(
                dict(
                    group=key,
                    model=who,
                    n=len(sub),
                    weight_N=W,
                    min_error_N=delta.min(),
                    max_error_N=delta.max(),
                    mean_error_N=delta.mean(),
                    mean_abs_error_N=delta.abs().mean(),
                    max_abs_error_N=abs(delta).max(),
                    rms_N=np.sqrt(np.mean(delta**2)),
                )
            )
    print(save(h, "steady_summary").round(4).to_string(index=False))


def time_runs():
    markers = pd.read_csv(CAUSE / "results/markers.csv").set_index("case")
    rows = []
    signals = []
    for name in PRIMARY + EXTRA:
        b = pd.read_csv(RAW / (name + ".csv"))
        ref = bob_input(name)
        assert len(b) == len(ref)
        assert (b.normal_N - ref.total_Fz_N).abs().max() < 0.1
        for k in CORNERS:
            assert (b[k + "_N"] - ref[k + "_Fz_N"]).abs().max() < 0.05
        off = (BASE / "ac" / ("off_" + name + ".npz")).exists()
        variants = {}
        end = min(b.time_s.iloc[-1], ref.time_s.iloc[stop(ref) - 1])
        for pref in ["", "off_"] if off else [""]:
            d = ac_input(name, "off" if pref else "normal")
            with np.load(BASE / "ac" / (pref + name + ".npz"), allow_pickle=False) as obj:
                x = obj["x"][int(obj["pre"]) :].astype(float)[: len(d)]
            assert np.all(x[:, 38] == int(pref == "")) and not x[:, 14].any()
            assert np.allclose(
                x[::2, 4:7][: len(ref)], np.array([ref.gas, ref.brake, -ref.hand_deg / 120]).T, atol=1e-6
            )
            if pref:
                assert not x[:, 12].any()
            end = min(end, d.time_s.iloc[stop(d) - 1])
            variants["AC off" if pref else "AC"] = x
        ts0 = 0.0
        if name in PRIMARY:
            ts0 = 1.92
            mark = ts0 + markers.at[name, "horizon_s"]
            assert end >= mark - 1e-7
            end = mark
        elif name in ["corner_L", "corner_R", "coast"]:
            ts0 = 1.62
            end = 1.92
        end = 0.006 * int((end + 1e-7) / 0.006)
        i0, i1 = round(ts0 / 0.006), round(end / 0.006)
        qq = b.iloc[i0 : i1 + 1]
        n = qq[[k + "_N" for k in CORNERS]].values
        base = dict(case=name, start_s=ts0, end_s=end, group="pickup" if name in PRIMARY else "control")
        qb = load_balance(
            qq.z_moment_kg_m.values, qq.vertical_momentum_kg_mps.values, n, np.zeros(len(qq)), 0.006
        )
        qb.update(
            direct_mean_error_N=integrand(qq.error_N.values),
            projection_y_N=integrand(qq.projected_lateral_N.values),
            projection_x_N=integrand(qq.projected_longitudinal_N.values),
            reference_origin_shift_N=integrand(qq.sprung_offset_term_N.values),
        )
        assert abs(qb["direct_mean_error_N"] - qb["mean_force_error_N"]) < 0.08
        rows.append({**base, "model": "BobSim", **qb})
        sig = pd.DataFrame(
            dict(
                case=name,
                t_s=qq.time_s.values - ts0,
                bob_N=qq.normal_N.values,
                bob_dPz_N=qq.dPz_N.values,
                bob_rear_N=qq.rear_N.values,
                bob_residual_N=qq.error_N.values,
                bob_lateral_N=qq.projected_lateral_N.values,
                bob_longitudinal_N=qq.projected_longitudinal_N.values,
            )
        )
        for label, x in variants.items():
            y = x[2 * i0 : 2 * i1 + 1]
            assert np.all(abs(y[:, [65, 95, 125, 155]]) < 1e-5)
            z, p, n = ac_xyz(y)
            a = load_balance(z, p, n, y[:, 12], 0.003)
            rows.append({**base, "model": label, **a})
            k = "off_" if label == "AC off" else "ac_"
            sig[k + "N"] = n[::2].sum(axis=1)
            sig[k + "rear_N"] = n[::2, 2:].sum(axis=1)
            sig[k + "Pz_Ns"] = p[::2]
            sig[k + "script_N"] = y[::2, 12]
        signals.append(sig)
    t = save(rows, "dynamic")
    save(pd.concat(signals, ignore_index=True), "traces")
    print(
        t[t.group == "pickup"]
        .groupby("model")[["mean_force_error_N", "mean_script_force_N", "with_script_N", "weak_error_N"]]
        .agg(["min", "max", "mean"])
        .round(4)
        .to_string()
    )
    return t


if __name__ == "__main__":
    stationary()
    comparison(ac_steady())
    time_runs()
