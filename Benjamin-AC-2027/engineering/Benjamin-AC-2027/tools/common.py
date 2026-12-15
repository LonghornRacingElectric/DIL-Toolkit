"""Shared build conventions. No read from installed car folders."""

import json, hashlib, math, os
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ID = "lhre_benjamin27_r20"
PAD = "lhre_benjamin27_lab"
TREE = Path(os.getenv("B27_CONTENT", ROOT / "out" / "assettocorsa" / "content"))
CAR = TREE / "cars" / ID
TRACK = TREE / "tracks" / PAD
INPUT = ROOT / "inputs"
SRC = ROOT / "src"
RESULT = ROOT / "results"
V = json.loads((INPUT / "vehicle.json").read_text())
P = json.loads((INPUT / "road_parameters.json").read_text())
CFG = json.loads((SRC / "calibration.json").read_text())
XF = -V["sprung_cg"][0]
XR = XF - V["wb"]
H = V["sprung_cg"][2]
R = P["UNLOADED_RADIUS"]
K = P["VERTICAL_STIFFNESS"]


def put(path, s):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(s.strip() + "\n", encoding="utf8", newline="\n")


def dump(path, obj):
    put(path, json.dumps(obj, indent=2, sort_keys=True, allow_nan=False))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fmt(v):
    if isinstance(v, (list, tuple, np.ndarray)):
        return ",".join(fmt(u) for u in v)
    if isinstance(v, (float, np.floating)):
        return f"{v:.10f}".rstrip("0").rstrip(".") if abs(v) > 5e-11 else "0"
    return str(v)


def ini(path, sections):
    s = ""
    for name, values in sections.items():
        s += f"[{name}]\n" + "".join(f"{key}={fmt(v)}\n" for key, v in values.items()) + "\n"
    put(path, s)


def table(path, rows):
    put(path, "\n".join(fmt(x) + "|" + fmt(y) for x, y in rows))


def grid(f):
    return list(range(0, 1801, 25)) + [2000, 3000, 5000]


def full_torque(rpm):
    m = V["driveline"]["pMotor"]
    v = V["driveline"]["pVCU"]
    om = rpm * math.pi / 30
    pt = V["controller_defaults"]["loss_rpm_W"]
    a, b = pt[min(len(pt) - 2, rpm // 1000) :][:2]
    loss = a[1] + (b[1] - a[1]) * (rpm - a[0]) / (b[0] - a[0])
    request = min(v["tau_max"] * max(v["w_eps"], om), v["P_max_mot"])
    power = max(0, min(m["P_mech_peak"], m["eta_mot"] * request - loss))
    return min(m["T_peak"], m["Kt_Nm_per_A"] * m["I_peak_2min"], power / math.hypot(om, m["w_eps"]))


def tyre_mu(f):
    f = max(P["FZMIN"], min(P["FZMAX"], f))
    d = (f - P["FNOMIN"]) / P["FNOMIN"]
    return P["PDX1"] + d * P["PDX2"], abs(P["PDY1"] + d * P["PDY2"])
