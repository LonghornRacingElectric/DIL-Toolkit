"""Signal definitions and protected input reader. Never time-shift or amplitude-match records."""

from pathlib import Path
import json, sys, os
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CAR = Path(os.getenv("BB_WK", HERE.parents[1] / "Benjamin-AC-2027"))
AC = HERE / "ac"
BOB = HERE / "bob"
RESULT = HERE / "results"
DATA = HERE / "telemetry"
for p in [RESULT, DATA]:
    p.mkdir(exist_ok=True)
sys.path[:0] = [str(CAR / "checks"), str(CAR / "tools")]
from experiment import (
    input_at,
    plan,
    scenarios as scenarios,
    jobs as jobs,
    H as H,
    BASE as BASE,
    SYMM as SYMM,
    STOPPED,
    CORE as CORE,
    LONG,
)

V = json.loads((CAR / "inputs/vehicle.json").read_text())
TIRE = json.loads((CAR / "inputs/road_parameters.json").read_text())
LR = V["wb"]
STEER = 4.22694
G = 9.80665
CORNERS = ["FL", "FR", "RL", "RR"]
METRICS = ["speed_mps", "hand_deg", "roll_deg", "pitch_deg", "yaw_dps", "lat_g", "beta_deg", "torque_Nm"]
TIRES = [
    i + "_" + c
    for c in (
        "Fz_N",
        "Fy_N",
        "Fx_N",
        "Mz_Nm",
        "alpha_deg",
        "camber_deg",
        "kappa",
        "omega",
        "jounce_mm",
        "heading_deg",
    )
    for i in CORNERS
]
COMMON = METRICS + ["yaw_rps"] + TIRES
OPEN = ["time_s", "gas", "brake", "acc_g", "s_m", "y_m", "heading_rad", "rpm"] + COMMON
GROUPS = {
    "normal": "",
    "off": "off_",
    "mirror": "mirror_",
    "repeat": "repeat_",
    "verify1": "verify1_",
    "verify2": "verify2_",
}
LIMITS = {
    "Fz_N": (TIRE["FZMIN"], TIRE["FZMAX"]),
    "alpha_deg": (np.degrees(TIRE["ALPMIN"]), np.degrees(TIRE["ALPMAX"])),
    "kappa": (TIRE["KPUMIN"], TIRE["KPUMAX"]),
    "ia_deg": (np.degrees(TIRE["CAMMIN"]), np.degrees(TIRE["CAMMAX"])),
}


def direction(name):
    if name.endswith("_L"):
        return 1
    if name.endswith("_R"):
        return -1
    return 0


def wheels(df, key):
    return df[[i + "_" + key for i in CORNERS]].to_numpy(dtype="float64")


def derive(df, mirror=False):
    y = df.astype("float64", copy=True)
    y["yaw_dps"] = np.degrees(y.yaw_rps)
    z = wheels(y, "Fz_N")
    h = wheels(y, "heading_deg")
    a = wheels(y, "alpha_deg")
    t = np.radians(h)
    fx = wheels(y, "Fx_N")
    fy = wheels(y, "Fy_N")
    body = fx * np.sin(t) + fy * np.cos(t)
    y["total_Fz_N"] = z.sum(axis=1)
    y["balance_pct"] = 100 * z[:, :2].sum(axis=1) / np.maximum(y.total_Fz_N, 1.0)
    y["front_angle_deg"] = h[:, :2].mean(axis=1) - h[:, 2:].mean(axis=1)
    y["geom_deg"] = np.degrees(LR * y.yaw_rps / y.speed_mps.clip(lower=0.2))
    y["excess_deg"] = y.hand_deg / STEER - y.geom_deg
    for name, sel in [("front", slice(None, 2)), ("rear", slice(2, None))]:
        y[name + "_Fz_N"] = z[:, sel].sum(axis=1)
        y[name + "_Fy_N"] = body[:, sel].sum(axis=1)
        y[name + "_alpha_deg"] = (a[:, sel] * z[:, sel]).sum(axis=1) / np.maximum(
            z[:, sel].sum(axis=1), 1.0
        )
    y["front_minus_rear_deg"] = y.front_alpha_deg - y.rear_alpha_deg
    y["min_load_N"] = z.min(axis=1)
    y["max_load_N"] = z.max(axis=1)
    y["max_abs_alpha_deg"] = np.abs(a).max(axis=1)
    y["peak_rear_kappa"] = wheels(y, "kappa")[:, 2:].max(axis=1)
    s = np.array([1, -1, 1, -1]) if mirror else np.ones(4)
    vals = {
        "Fz_N": z,
        "alpha_deg": a * s,
        "kappa": wheels(y, "kappa"),
        "ia_deg": -s * wheels(y, "camber_deg"),
    }
    for key, (lo, hi) in LIMITS.items():
        y["out_" + key] = ((vals[key] < lo) | (vals[key] > hi)).sum(axis=1)
    y["out_slip"] = (y.out_alpha_deg + y.out_kappa > 0).astype(int)
    return y


EXTRA_COLS = [
    "total_Fz_N",
    "balance_pct",
    "front_angle_deg",
    "geom_deg",
    "excess_deg",
    "front_Fz_N",
    "rear_Fz_N",
    "front_Fy_N",
    "rear_Fy_N",
    "front_alpha_deg",
    "rear_alpha_deg",
    "front_minus_rear_deg",
    "min_load_N",
    "max_load_N",
    "max_abs_alpha_deg",
    "peak_rear_kappa",
    "out_Fz_N",
    "out_alpha_deg",
    "out_kappa",
    "out_ia_deg",
    "out_slip",
]


def save(table, path):
    if not isinstance(table, pd.DataFrame):
        table = pd.DataFrame(table)
    if not isinstance(path, Path):
        path = RESULT / (path + ".csv")
    path.parent.mkdir(exist_ok=True, parents=True)
    table.to_csv(path, index=False, float_format="%.10g", lineterminator="\n")
    return table


def check_frames(x):
    assert x.shape[1] == 160 and np.isfinite(x).all()
    assert np.all(np.diff(x[:, 0]) == 1) and np.ptp(x[:, 15]) == 0
    assert np.max(abs(x[:, 2] - 0.003)) < 1e-8
    assert np.max(abs(x[:, 1] - 0.003 * np.arange(1, len(x) + 1))) < 2e-6


def decode():
    # Re-use the frozen release's frame conventions. Reading does not activate the game.
    os.environ.setdefault("BB_AC", str(HERE / "offline"))
    os.environ.setdefault("BB_TMP", str(HERE / "offline"))
    os.environ.setdefault("BB_DOC", str(HERE / "offline"))
    import holds, dynamic

    return holds, dynamic


def ac_steady(path):
    holds, _ = decode()
    rows = []
    with np.load(path, allow_pickle=False) as z:
        v = float(z["v"])
        h = z["hand"].tolist()
        delay, period = float(z["delay"]), float(z["period"])
        x = z["x"]
        check_frames(x)
        seq = holds.extract(x, v, h, delay, period)
        for i, rec in enumerate(seq):
            end = delay + (i + 1) * period
            q = x[(x[:, 1] > end - 0.68) & (x[:, 1] <= end)]
            assert (
                np.all(q[:, 14] == z["mirror"]) and np.all(q[:, 38] == z["mode"]) and np.all(q[:, 39] == 0)
            )
            assert len(q) in (226, 227) and len(q) == rec["count"]
            assert abs(rec["speed_mps"] - v) < 0.04 and abs(rec["hand_deg"] - h[i]) < 2e-4
            # Tail-window sensitivity for reporting. Use the exact mean of V*r.
            d = holds.frames(q)
            rec["tail_shift_g"] = float(np.mean(d["lat_g"][-113:], dtype="float64")) - rec["lat_g"]
            rec["head_to_tail_g"] = float(
                np.mean(d["lat_g"][-50:], dtype="float64") - np.mean(d["lat_g"][:50], dtype="float64")
            )
            rec.update(
                group=path.stem.split("_")[0],
                trial=path.stem,
                station=i + 1,
                model="AC",
                side=int(np.sign(h[i])),
                v=v,
                h=h[i],
                end_s=end,
                n_raw=len(x),
            )
            rows.append(rec)
    return rows


def ac_input(name, group="normal"):
    _, dynamic = decode()
    path = AC / (GROUPS[group] + name + ".npz")
    with np.load(path, allow_pickle=False) as z:
        assert (
            str(z["case"]) == name
            and z["mode"] == int(group != "off")
            and z["mirror"] == int(group == "mirror")
        )
        x = z["x"]
        check_frames(x)
        cmd = z["cmd"]
        pre = int(z["pre"])
        assert np.max(abs(cmd[pre:, :3] - x[pre:, 4:7])) < 1e-6
        assert (
            np.all(x[pre:, 14] == z["mirror"])
            and np.all(x[pre:, 38] == z["mode"])
            and np.all(x[pre:, 39] == 0)
        )
        out = dynamic.table(x, pre).astype("float64")
        target, T = plan(name)
        assert abs(out.speed_mps.iloc[0] - target) < 0.05
        out = out[out.time_s <= T + 1.0e-8].copy()
        assert abs(out.time_s.iloc[-1] - T) < 0.003001
        expected = np.array([input_at(name, t) for t in out.time_s])
        err = np.abs(out[["gas", "brake", "hand_deg"]].values - expected)
        assert (err.max(axis=0) < [1.0e-6, 1.0e-6, 2.0e-4]).all()
        return derive(out, group == "mirror")


def bob_input(name, group="normal"):
    suffix = "_transient_fine" + ("_rk" if group == "independent" else "") + ".csv"
    folder = BOB / group if group in ["mirror", "independent"] else BOB
    q = pd.read_csv(folder / "maneuvers" / (name + suffix))
    assert np.max(abs(q.time_s - 0.006 * np.arange(len(q)))) < 1e-8
    assert np.isfinite(q.values).all()
    assert abs(q.time_s.iloc[-1] - plan(name)[1]) < 0.006001 or (
        name in STOPPED + LONG and abs(q.beta_deg.iloc[-1]) > 9
    )
    return derive(q, group == "mirror")


def read_pair(name, group="normal"):
    b = bob_input(name, group)
    ac = ac_input(name, group)
    a = ac.iloc[: 2 * len(b) : 2].reset_index(drop=True)
    assert abs(len(a) - len(b)) == 0 and (a.time_s - b.time_s).abs().max() < 1e-8
    req = ["gas", "brake", "hand_deg"]
    errors = abs(b[req] - a[req]).max()
    assert (errors < [1e-6, 1e-6, 2e-4]).all()
    assert abs(a.speed_mps.iloc[0] - b.speed_mps.iloc[0]) < 0.05
    return b, a, ac, errors


def bob_curves(group="normal"):
    if group == "normal":
        q = pd.read_csv(BOB / "trims.csv")
    else:
        q = pd.concat(
            [pd.read_csv(BOB / group / ("trim_" + side + ".csv")) for side in ["L", "R"]], ignore_index=True
        )
    assert q.residual.max() < 1.0e-6 and q.base.eq(False).all()
    b = derive(q[[c for c in COMMON if c != "yaw_dps"]], group == "mirror")
    b["residual"] = q.residual
    b["model"] = "BobSim"
    b["group"] = group
    b["h"] = q.hand_deg.astype(int)
    b["v"] = q.speed_mps.astype(int)
    b["side"] = q.side.astype(int)
    return b


def station(filelist):
    t = pd.DataFrame([s for path in filelist for s in ac_steady(path)])
    a = derive(t.drop(columns=["model", "group", "trial"]))
    for key in ["model", "group", "trial"]:
        a[key] = t[key]
    if (t.group == "mirrorhold").all():
        a["out_ia_deg"] = derive(t.drop(columns=["model", "group", "trial"]), True).out_ia_deg
    return a
