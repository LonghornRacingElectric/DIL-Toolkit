"""Direct, unsmoothed comparison at common timestamps. No fitted time shifts."""

from common import *
import pandas as pd
import sys

AX = ["FL", "FR", "RL", "RR"]
DYNAMIC = [
    "accel",
    "fast",
    "pull",
    "step",
    "slalom",
    "weave",
    "brake",
    "trail",
    "exit",
    "chicane",
    "hairpin",
    "coast",
    "stop",
    "cones",
    "chirp",
    "transfer",
    "lock",
    "wide",
    "launch",
]
EXTRAS = ["long", "practice"]
STRESS = ["lock", "wide", "launch"]
HOLDOUT = ["cones", "chirp", "transfer"]


def folder(key):
    return RESULT / "runs" / key


def get(path):
    if path.exists():
        return pd.read_csv(path)
    if Path(str(path) + ".gz").exists():
        return pd.read_csv(str(path) + ".gz")
    raise FileNotFoundError(str(path))


def ac(key, name):
    return get(folder(key) / (name + ".csv"))


STARTS = {"accel", "fast", "pull", "launch", "wide", "lane_accel", "lane_fast"}


def bob(name, model="transient"):
    # From rest, use the 0.5 ms reference after the independent convergence study.
    # The 1 ms files remain available under the 'original' model. No silent fallback.
    if model == "transient" and (name in STARTS or name.startswith("edge")):
        model = "transient_fine"
    elif model == "original":
        model = "transient"
    return get(INPUT / "maneuvers" / (name + "_" + model + ".csv"))


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)))


def mae(x):
    return float(np.mean(np.abs(np.asarray(x))))


def at(trace, column, target, channel="time_s"):
    found = np.flatnonzero(trace[column].to_numpy() >= target)
    if len(found) == 0:
        return None
    i = found[0]
    return float(
        np.interp(
            target, trace[column].iloc[max(i - 1, 0) : i + 1], trace[channel].iloc[max(i - 1, 0) : i + 1]
        )
    )


def corners(frame, var):
    return frame[[a + "_" + var for a in AX]].to_numpy()


def trim_data(key, group):
    x = ac(key, group)
    r = get(INPUT / ("circles.csv" if group == "circle" else "turns.csv"))
    if group != "circle":
        x = x[x.target_hand_deg != 0].reset_index(drop=True)
    r = r[(r.residual < 1e-6) & (r.hand_deg != 0)]
    assert len(x) == len(r)
    order = []
    for s in x.itertuples():
        i = ((r.speed_mps - s.target_speed_mps) ** 2 + (r.hand_deg - s.target_hand_deg) ** 2).idxmin()
        assert abs(r.loc[i, "speed_mps"] - s.target_speed_mps) < 1.0e-6
        assert abs(r.loc[i, "hand_deg"] - s.target_hand_deg) < 1.0e-6
        order.append(i)
    assert len(set(order)) == len(order)
    return x, r.loc[order].reset_index(drop=True)


def valid(x, r):
    minimum = np.minimum(corners(x, "Fz_N").min(axis=1), corners(r, "Fz_N").min(axis=1))
    maximum = np.maximum(corners(x, "Fz_N").max(axis=1), corners(r, "Fz_N").max(axis=1))
    return (minimum >= P["FZMIN"]) & (maximum <= P["FZMAX"])


def static(x, r):
    a = dict(points=len(r))
    for k in [
        "speed_mps",
        "hand_deg",
        "lat_g",
        "yaw_rps",
        "roll_deg",
        "pitch_deg",
        "beta_deg",
        "torque_Nm",
    ]:
        e = (x[k] - r[k]).to_numpy()
        a[k] = {"mae": mae(e), "worst": float(max(abs(e))), "rms": rms(e)}
    for k in [
        "Fz_N",
        "Fx_N",
        "Fy_N",
        "Mz_Nm",
        "alpha_deg",
        "kappa",
        "camber_deg",
        "heading_deg",
        "jounce_mm",
    ]:
        e = corners(x, k) - corners(r, k)
        a[k] = {"mae": mae(e), "worst": float(abs(e).max()), "rms": rms(e)}
    return a


def at_reference(a, r):
    ix = np.rint(r.time_s / 0.003).astype(int)
    x = a.iloc[ix].reset_index(drop=True)
    assert np.max(np.abs(x.time_s - r.time_s)) < 1e-6
    return x


def compare(a, r, name, check=True):
    x = at_reference(a, r)
    z = dict(
        name=name,
        category="stress" if name in STRESS else "holdout" if name in HOLDOUT else "nominal",
        n=len(x),
    )
    for k in ["hand_deg", "gas", "brake"]:
        z[k + "_max_input_error"] = abs(x[k] - r[k]).max()
        if check:
            assert z[k + "_max_input_error"] < 2e-4, (name, k, z[k + "_max_input_error"])
    z.update(AC_initial_mps=x.speed_mps.iloc[0], BobSim_initial_mps=r.speed_mps.iloc[0])
    if check:
        assert abs(x.speed_mps.iloc[0] - r.speed_mps.iloc[0]) < 0.05
        assert np.all(np.diff(x.frame) == 2)
    for label, d in [("AC", a), ("BobSim", r)]:
        c = d[d.time_s <= r.time_s.iloc[-1] + 1.0e-7]
        z[label + "_t75_s"] = at(c, "s_m", 75)
        z[label + "_y75_m"] = at(c, "s_m", 75, "y_m")
        z[label + "_t100_s"] = at(c, "speed_mps", 100 / 3.6)
        z[label + "_v_end_mps"] = c.speed_mps.iloc[-1]
        z[label + "_s_end_m"] = c.s_m.iloc[-1]
        z[label + "_y_end_m"] = c.y_m.iloc[-1]
        z[label + "_yaw_peak_rps"] = c.yaw_rps.abs().max()
        z[label + "_roll_peak_deg"] = c.roll_deg.abs().max()
        z[label + "_rear_slip_peak"] = np.abs(corners(c, "kappa")[:, 2:]).max()
        z[label + "_front_slip_min"] = corners(c, "kappa")[:, :2].min()
        z[label + "_min_Fz_N"] = corners(c, "Fz_N").min()
        z[label + "_max_Fz_N"] = corners(c, "Fz_N").max()
        z[label + "_max_alpha_deg"] = np.abs(corners(c, "alpha_deg")).max()
        z[label + "_negative_inclination_share"] = (corners(c, "camber_deg") > 0).mean()
        z[label + "_excess_slip_share"] = (
            (np.abs(corners(c, "alpha_deg")) > np.degrees(P["ALPMAX"]))
            | (corners(c, "kappa") < P["KPUMIN"])
            | (corners(c, "kappa") > P["KPUMAX"])
        ).mean()
    for k in [
        "speed_mps",
        "yaw_rps",
        "roll_deg",
        "pitch_deg",
        "beta_deg",
        "s_m",
        "y_m",
        "heading_rad",
        "acc_g",
        "lat_g",
        "torque_Nm",
    ]:
        e = x[k] - r[k]
        if k == "beta_deg":
            e = e[(x.speed_mps > 3) & (r.speed_mps > 3)]
        z[k + "_rms"] = rms(e) if len(e) else None
    for k in [
        "Fz_N",
        "Fx_N",
        "Fy_N",
        "Mz_Nm",
        "alpha_deg",
        "kappa",
        "camber_deg",
        "jounce_mm",
        "heading_deg",
        "omega",
    ]:
        z[k + "_rms"] = rms(corners(x, k) - corners(r, k))
    # A separate timing diagnostic. No delay is applied in any reported tracking errors.
    k = "yaw_rps"
    if abs(r[k]).max() > 0.1:
        n = np.rint(r.time_s / 0.003).astype(int).to_numpy()[15:-15]
        u = a[k].to_numpy()
        v = r[k].to_numpy()[15:-15]
        z["yaw_lag_ms"] = 3 * min(range(-20, 21), key=lambda offset: rms(u[n + offset] - v))
    return z


def controls(key, scenes=DYNAMIC):
    rows = []
    for scene in scenes:
        f = folder(key) / (scene + ".npz")
        rec = np.load(f)
        x = rec["x"][int(rec["pre"]) :]
        assert np.isfinite(x).all() and np.all(np.diff(x[:, 0]) == 1)
        assert abs(x[:, 2] - 0.003).max() < 0.00001
        w = x[:, 40:].reshape(-1, 4, 30)
        e = w[1:, :, 4:6] - w[:-1, :, 10:12]
        spin = w[1:, :, 0] - w[:-1, :, 9]
        rows.append(
            dict(
                name=scene,
                ticks=len(x),
                delivered_pairs=len(e) * 4,
                peak_force_error_N=np.abs(e).max(),
                rms_force_error_N=rms(e),
                front_spin_rms_rad_s=rms(spin[:, :2]),
                rear_spin_rms_rad_s=rms(spin[:, 2:]),
                max_ffb=abs(x[:, 11]).max(),
                physics_hz=1 / float(x[0, 2]),
                frame_N_max=abs(x[:, 10]).max(),
                normal_N_max=abs(x[:, 12]).max(),
                moment_Nm_max=abs(x[:, 13]).max(),
                surface_grip_min=w[:, :, 2].min(),
                surface_grip_max=w[:, :, 2].max(),
            )
        )
    return pd.DataFrame(rows)


def main(label, steady=None):
    steady = steady or label
    summary = {}
    p = RESULT / "scores"
    p.mkdir(parents=True, exist_ok=True)
    for group in ["turns", "circle", "off"]:
        x, r = trim_data(steady, group)
        qualifies = valid(x, r)
        summary[group] = static(x, r)
        if group == "circle":
            summary["circle_load_covered"] = static(x[qualifies], r[qualifies])
            summary["circle_load_extrapolation"] = static(x[~qualifies], r[~qualifies])
        if group == "turns":
            b = get(INPUT / "turns_bare.csv")
            b = b.sort_values(["speed_mps", "hand_deg"]).reset_index(drop=True)
            for s, d in [("AC", x), ("coupled", r)]:
                d = d.sort_values(
                    ["target_speed_mps", "target_hand_deg"] if s == "AC" else ["speed_mps", "hand_deg"]
                ).reset_index(drop=True)
                assert np.max(abs(d.hand_deg - b.hand_deg)) < 1.0e-4
                summary[s + "_to_forces_only"] = static(d, b)
        frame = pd.concat([r.add_prefix("BobSim_"), x.add_prefix("AC_")], axis=1).copy()
        frame["load_in_range"] = qualifies
        frame["lat_error_g"] = x.lat_g - r.lat_g
        frame["AC_radius_m"] = x.speed_mps / abs(x.yaw_rps)
        frame.to_csv(p / (group + ".csv"), index=False, float_format="%.10g")
        print(
            group, len(x), "range", int(qualifies.sum()), "mean |error g|", summary[group]["lat_g"]["mae"]
        )
    dump(p / "steady.json", summary)
    for run in [label, "raw", "mirror"]:
        for model in ["transient", "direct", "transient_fine", "original"] if run == label else ["transient"]:
            rows = []
            for name in DYNAMIC:
                try:
                    a = ac(label if run == label else label + "_" + run, name)
                    r = bob(name, model)
                except FileNotFoundError:
                    if run == label and model == "transient":
                        raise
                    continue
                rows.append(compare(a, r, name))
            pd.DataFrame(rows).to_csv(
                p / ((run if run != label else "default") + "_" + model + ".csv"),
                index=False,
                float_format="%.9g",
            )
    c = controls(label, DYNAMIC + EXTRAS)
    c.to_csv(p / "delivery.csv", index=False, float_format="%.9g")
    print("Tick comparisons", c.delivered_pairs.sum(), "largest discrepancy", c.peak_force_error_N.max())
    print("AC measurements", folder(label).name, "steady", folder(steady).name)


if __name__ == "__main__":
    main(*sys.argv[1:])
