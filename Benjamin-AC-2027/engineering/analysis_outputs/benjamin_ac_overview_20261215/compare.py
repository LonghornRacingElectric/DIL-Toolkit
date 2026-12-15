"""Read the saved AC on/off pairs and reduced reference. No game or physics runs."""

from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "benjamin_balance_20261215"
CAR = HERE.parents[1] / "Benjamin-AC-2027"
KEY = "content/cars/lhre_benjamin27_r20/data/script.lua"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    checked = set()
    for name in ["raw.sha256", "SHA256SUMS.txt"]:
        for row in (STUDY / name).read_text(encoding="utf-8").splitlines():
            h, rel = row.split("  ", 1)
            p = (STUDY / rel).resolve()
            assert STUDY in p.parents and digest(p) == h, rel
            checked.add(p)
    src = json.loads((STUDY / "provenance.json").read_text())
    assert digest(CAR / "out/assettocorsa" / KEY) == src["ac_capture"]["driver_script"]
    return checked


def rms(x):
    return float(np.sqrt(np.mean(x**2)))


def signals(raw):
    # Sign is positive left at the steering wheel, positive up for hub force.
    return np.column_stack([-120 * (raw[:, 37] - raw[:, 6]), raw[:, 10], raw[:, 12], raw[:, 13]])


def compare():
    checked = verify()
    baseline = pd.read_csv(STUDY / "results/errors.csv").set_index("case")
    switches = pd.read_csv(STUDY / "results/control_inputs.csv").query("group=='off'").set_index("case")
    assert switches.index.is_unique and len(switches) == 15
    rows = []
    for name in switches.index:
        path = STUDY / "telemetry" / (name + ".csv")
        assert path in checked
        t = pd.read_csv(path).query("scored==1")
        n = len(t)
        assert np.allclose(t.time_s, np.arange(n) * 0.006)
        fz = t[["bob_" + wheel + "_Fz_N" for wheel in ["FL", "FR", "RL", "RR"]]].to_numpy()
        row = dict(
            case=name, maneuver=baseline.at[name, "label"], duration_s=t.time_s.iloc[-1], paired_ticks=n
        )
        controls = None
        for mode, prefix, score in [("on", "", baseline), ("off", "off_", switches)]:
            assert n == score.at[name, "ticks"]
            path = STUDY / "ac" / (prefix + name + ".npz")
            assert path in checked
            with np.load(path, allow_pickle=False) as a:
                start = int(a["pre"])
                raw = a["x"][start : start + 2 * n - 1].astype(float)
            assert (
                len(raw) == 2 * n - 1
                and np.allclose(raw[:, 2], 0.003)
                and np.all(np.diff(raw[:, 0]) == 1)
            )
            assert np.all(raw[:, 38] == int(mode == "on")) and not np.any(raw[:, [39, 14]])
            if mode == "on":
                controls = raw[:, 4:7]
                maxima = np.max(np.abs(signals(raw)), axis=0)
                row.update(
                    peak_lead_deg=maxima[0],
                    peak_parallel_N=maxima[1],
                    peak_abs_net_normal_N=maxima[2],
                    peak_tensor_Nm=maxima[3],
                )
            else:
                assert np.allclose(raw[:, 4:7], controls, rtol=0, atol=1e-6)
                assert np.max(np.abs(signals(raw))) < 1e-7
            x = raw[::2]
            yaw = np.degrees(np.sum(x[:, 22:25] * x[:, [35, 29, 32]], axis=1))
            dev = rms(yaw - t.bob_yaw_dps.to_numpy())
            wheel = rms(x[:, [43, 73, 103, 133]] - fz)
            assert abs(dev - score.at[name, "yaw_dps_rms"]) < 1e-5
            assert abs(wheel - score.at[name, "Fz_N_rms"]) < 1e-4
            row[mode + "_yaw_rms_deg_s"] = dev
            row[mode + "_wheel_load_rms_N"] = wheel
        rows.append(row)
    out = pd.DataFrame(rows)
    for stem in ["yaw_rms_deg_s", "wheel_load_rms_N"]:
        diff = out["on_" + stem] - out["off_" + stem]
        out["on_minus_off_" + stem] = diff
        print(
            stem,
            "improved",
            int((diff < 0).sum()),
            "of",
            len(out),
            "median paired difference",
            diff.median(),
        )
    print("Shared scored samples", int(out.paired_ticks.sum()))
    out.to_csv(HERE / "correlation.csv", float_format="%.10g", index=False)


if __name__ == "__main__":
    compare()
