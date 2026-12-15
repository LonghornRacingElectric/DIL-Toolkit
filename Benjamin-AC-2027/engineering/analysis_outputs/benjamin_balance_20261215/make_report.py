"""Assemble one offline report. All series use actual recorded or simulated samples."""

import base64, gzip, sys, json, hashlib
import pandas as pd
import numpy as np
from samples import HERE, RESULT, DATA, ac_input, bob_input, scenarios, LONG, STEER, LR
from events import stop
from rotation import measure


def encode_records(df):
    return json.loads(df.to_json(orient="records", double_precision=8))


def compress(path):
    return base64.b64encode(gzip.compress(path.read_bytes(), compresslevel=3, mtime=0)).decode("ascii")


def pack(d, s):
    y = d.iloc[: stop(d)]
    y = y[y.time_s >= 1.92 - 1.0e-7].copy()
    inner = "RL" if s > 0 else "RR"
    data = np.array(
        [
            y.time_s - 1.92,
            -s * y.beta_deg,
            s * y.yaw_dps,
            s * y.lat_g,
            y[inner + "_kappa"] * 100,
            y.rear_Fz_N,
            -s * y.front_minus_rear_deg,
            y.geom_deg / y.front_angle_deg,
            y.torque_Nm,
            y.min_load_N,
            y.speed_mps,
            s * y.front_alpha_deg,
            s * y.rear_alpha_deg,
        ]
    )
    return np.round(data, 5).tolist()


def build(preview=False):
    raw = {}
    for key in [
        "limits",
        "gradients",
        "relative_gradients",
        "steady",
        "limit_reserve",
        "steady_reserve",
        "errors",
        "events",
        "long_events",
        "timing",
        "tire_domain",
        "thresholds",
        "synchronization",
        "projection_peaks",
        "integrator",
        "circles",
        "circle_gradients",
        "control_peaks",
        "control_inputs",
        "repeats",
        "actions",
        "rotation",
        "control_hold_deltas",
        "rack_grid",
        "rotation_controls",
        "rotation_pairs",
        "yaw_moments",
        "power_lift",
    ]:
        f = RESULT / (key + ".csv")
        if not f.exists() and preview:
            raw[key] = []
            continue
        df = pd.read_csv(f)
        if key == "steady":
            df = df[
                [
                    "model",
                    "v",
                    "side",
                    "h",
                    "lat_g",
                    "yaw_dps",
                    "total_Fz_N",
                    "min_load_N",
                    "front_alpha_deg",
                    "rear_alpha_deg",
                    "roll_deg",
                    "beta_deg",
                    "front_Fy_N",
                    "rear_Fy_N",
                    "out_ia_deg",
                    "out_Fz_N",
                    "lat_g_sd",
                    "excess_deg",
                ]
            ]
        if key == "circles":
            df = df[
                [
                    "model",
                    "target_g",
                    "target_radius_m",
                    "side",
                    "hand_abs_deg",
                    "radius_err_m",
                    "speed_mps",
                    "lat_err_g",
                ]
            ]
        raw[key] = encode_records(df)
    names = [r["case"] for r in raw["errors"]]
    if not preview:
        assert set(names) == set(scenarios() + LONG)
    cache = {}
    payload = {}
    for n in names:
        if n.startswith("drive"):
            s = 1 if n.endswith("_L") else -1
            b = bob_input(n)
            a = ac_input(n)
            if preview and not (RESULT / "rotation.csv").exists():
                raw["rotation"].extend([measure(n, m, q) for m, q in [("BobSim", b), ("AC", a)]])
            cache[n] = [pack(b, s), pack(a, s)]
        payload[n] = compress(DATA / (n + ".csv"))
    if preview:
        raw["rotation"] = encode_records(pd.DataFrame(raw["rotation"]))
    raw["power"] = cache
    raw.update(wb=LR, steer=STEER)
    template = (HERE / "report/template.html").read_text(encoding="utf8")
    content = template.replace("@@STYLE@@", (HERE / "report/style.css").read_text(encoding="utf8"))
    content = content.replace("@@SCRIPT@@", (HERE / "report/app.js").read_text(encoding="utf8"))
    content = content.replace(
        "@@DATA@@",
        json.dumps(raw, separators=(",", ":"), ensure_ascii=False, allow_nan=False).replace("<", r"\u003c"),
    )
    content = content.replace(
        "@@PAYLOAD@@",
        "\n".join(
            '<script type="application/x-gzip" id="raw-' + n + '">' + p + "</script>"
            for n, p in payload.items()
        ),
    )
    assert "@@" not in content
    path = HERE / ("preview.html" if preview else "Report.html")
    path.write_bytes(content.encode("utf8"))
    print(
        path.name,
        len(names),
        "cases",
        round(path.stat().st_size / 1e6, 1),
        "MB",
        hashlib.sha256(path.read_bytes()).hexdigest()[:20],
        flush=True,
    )


if __name__ == "__main__":
    build("--preview" in sys.argv)
