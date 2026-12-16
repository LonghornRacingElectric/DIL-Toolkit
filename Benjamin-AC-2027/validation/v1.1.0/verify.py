"""Recheck the saved v1.1.0 telemetry without running AC.

Run with the Python dependencies in the engineering requirements. The full-rate
results are authoritative. The plotted handling traces are decimated by eight.
"""
from pathlib import Path
from hashlib import sha256
import json
import zipfile
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

BASE = Path(__file__).resolve().parent
PACKAGE = BASE.parents[1]
ZIP = PACKAGE / "downloads" / "Benjamin-AC-2027-v1.1.0.zip"


def load(file):
    return pd.read_csv(BASE / (file + ".csv"))


def fit(x, y, scale):
    seed = np.linalg.lstsq(x, y, rcond=None)[0]
    return least_squares(lambda b: x @ b - y, seed, loss="soft_l1", f_scale=scale).x


def estimate():
    bins = load("orion-body-plot")
    slope, intercept = np.polyfit(bins.speed_mps**2, bins.vehicle_resistance_N, 1)
    print(f"Orion plot, {intercept:.1f} + {slope:.3f} v^2 N, CdA {2*slope/1.225:.3f} m2")
    assert abs(intercept - 62.7) < 2 and abs(2*slope / 1.225 - .60) < .02
    d = load("orion-windows")
    j = d.loc[d.trace == "spin"]
    b = d.loc[d.trace == "bare"]
    assert j.run.nunique() == 3 and b.run.nunique() == 8
    spin = fit(np.c_[np.ones(len(j)), j.v_mps, j.v_mps**2], j.decel_mps2.values, .25)
    v = b.v_mps.values
    free = np.c_[np.ones(len(v)), v, v**2] @ spin
    x = np.c_[.5 * 1.225 * v**2, pd.get_dummies(b.run).values]
    for inertia in [.20, .45, .62, .80]:
        force = (261.07265114 + (.04+inertia)/.2045**2)*b.decel_mps2.values - free*inertia/.2045**2
        c = fit(x, force, 18)
        print(f"Assumed rear J {inertia:.2f} kg m2, CdA {c[0]:.3f} m2, mean residual {c[1:].mean():.1f} N")


def handling():
    h = load("handling")
    r = h.loc[h.build == "v1.1.0"]
    assert h.run_id.is_unique and len(h) == 56 and len(r) == 40
    assert r.mirrored.eq(1).all() and r.groupby(["mode", "test"]).size().eq(2).all()
    assert r.peak_frame_N.eq(0).all()
    assert (r.peak_tensor_Nm.gt(0) == r["mode"].eq("ON")).all()
    assert r[r.test == "pickup32"].peak_abs_sideslip_deg.max() < 1
    assert r[r.test == "pickup40"].peak_abs_sideslip_deg.max() < 2
    assert r[r.test == "stay36"].peak_abs_sideslip_deg.max() < 1
    assert r[r.test != "pickup50"].yaw_1_after_release_dps.abs().max() < .1
    assert r[r.test == "pickup50"].peak_abs_sideslip_deg.min() > 90
    print(r.groupby("test").peak_abs_sideslip_deg.max().round(2).to_string())


def rack():
    tab = load("rack-traces")
    for label, q in tab.groupby("feedback"):
        q = q[(q.kmh > 39) & (q.hand_deg.abs() > 1)]
        t = q.geometry_R20_mz_Nm
        gain = (t @ q.ffb)/(t @ t)
        rms = np.sqrt(((q.ffb-gain*t)**2).mean())
        print(f"{label} normalized RMS vs reconstructed torque {rms:.5f}, gain {gain:.5f} /Nm")
        if label == "R20":
            assert rms < .015 and t.corr(q.ffb) > .995 and .03 < gain < .04
        else:
            assert rms > .02


def wheel():
    summary = load("wheel-summary").set_index("run_id")
    assert summary.index.is_unique
    packets = load("force-packets")
    assert set(packets.run_id) == set(summary.index)
    traces = load("wheel-traces")
    assert set(traces.run_id) == set(summary.index) and len(summary) == 19
    assert summary.clipped.eq(0).all() and summary.peak_wire_total.lt(1).all()
    assert summary.packets.gt(1000).all()
    new = summary[summary.index.str.startswith("v1.1.0-")]
    assert new.max_abs_cl.eq(0).all() and new.max_cd.eq(.6).all()
    for name, row in summary.iterrows():
        d = traces[traces.run_id == name]
        r = d[d.phase == row.phase]
        assert len(r) == row.n and d.t_s.is_monotonic_increasing
        assert abs(r.kmh.iloc[0] - row.start_kmh) < .001
        assert abs(r.kmh.iloc[-1] - row.end_kmh) < .001
        assert abs(d.kmh.max() - row.peak_kmh) < .001
        u = packets[packets.run_id == name]
        assert len(u) == row.packets and u.elapsed_us.is_monotonic_increasing
        assert u.in_phase.isin([0, 1]).all()
        magnitude = u.force_10000.abs()/10000
        assert magnitude.max() == row.peak_wire_total
        assert magnitude[u.in_phase == 1].max() == row.peak_wire_phase
        assert (magnitude >= 1).sum() == row.clipped
        # The telemetry trace is slower than the device. It can miss brief peaks.
        assert d.directinput.abs().max() <= row.peak_wire_total + .00001
        if row.phase == "coast":
            assert r[["gas", "brake", "motor_Nm"]].abs().max().max() < .001
        if row.case == "slalom":
            assert row.wire_correlation > .995
            assert r.directinput.min() < -.08 and r.directinput.max() > .08
    for mode in ["ON", "OFF"]:
        subset = new[new["mode"] == mode].set_index("case")
        coast = subset.loc["coast"]
        assert 21 < coast.start_kmh-coast.end_kmh < 23
        assert abs(coast.mean_rr_N - 61.9) < .1
        peak = subset.loc["speed"].peak_kmh/1.609344
        assert 74.5 < peak <= 75
        wire = subset.loc["slalom"].peak_wire_phase
        assert .46 < wire < .51
        print(f"{mode}, {peak:.2f} mph, {wire:.2%} peak DirectInput, "
              f"{coast.start_kmh:.2f} to {coast.end_kmh:.2f} km/h on lift")
    ratio = new.loc["v1.1.0-ON-slalom50"].peak_wire_phase / new.loc["v1.1.0-ON-slalom"].peak_wire_phase
    assert abs(ratio - .5) < .002
    assert -.32 < new.loc["v1.1.0-ON-lightbrake"].mean_long_g < -.29
    assert -.56 < summary.loc["original-ON-lightbrake"].mean_long_g < -.52
    assert new.loc["v1.1.0-OFF-low"].end_kmh < .01
    assert new.loc["v1.1.0-OFF-restart"].end_kmh > 8
    reverse = traces[(traces.run_id == "v1.1.0-ON-reverse") & (traces.phase == "coast")]
    assert reverse.forward_mps.iloc[0] < reverse.forward_mps.iloc[-1] < 0
    trials = load("correction-tests")
    pair = trials[(trials.gas == .45) & (trials.match == 1)].set_index("settings")
    assert len(pair) == 2 and pair.peak_motor_Nm.max() - pair.peak_motor_Nm.min() < .01
    assert pair.loc["original corrections"].peak_slip_deg > 56
    assert pair.loc["cross terms + lead"].peak_slip_deg < 10


def package():
    sums = (ZIP.parent / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    files = {name: digest for digest, name in map(str.split, sums)}
    assert set(files) == {ZIP.name, "Install-" + ZIP.stem + ".md"}
    for name, digest in files.items():
        assert sha256((ZIP.parent / name).read_bytes()).hexdigest() == digest
    guide = (ZIP.parent / ("Install-" + ZIP.stem + ".md")).read_text(encoding="utf-8")
    assert files[ZIP.name] in guide
    with zipfile.ZipFile(ZIP) as z:
        root = ZIP.stem + "/"
        manifest = json.loads(z.read(root + "manifest.json"))["files"]
        assert len(manifest) == 121 and len(z.namelist()) == 125
        assert len(z.namelist()) == len(set(z.namelist()))
        scripts = []
        for name, digest in sorted(manifest.items()):
            payload = z.read(root + "assettocorsa/" + name)
            assert sha256(payload).hexdigest() == digest
            assert name.startswith(("content/cars/", "content/tracks/", "apps/lua/"))
            if name.endswith("/data/script.lua"):
                scripts.append(payload)
        assert len(scripts) == 2 and b"local matching=true" in scripts[0]
        assert scripts[0].replace(b"local matching=true", b"local matching=false", 1) == scripts[1]
        for file in ("Install-Benjamin.ps1", "Check-2027Wheel.ps1"):
            assert sha256(z.read(root + file)).hexdigest() in guide
    print(f"Verified both scripts and {len(manifest)} files. ZIP SHA-256 {files[ZIP.name]}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions before verification.")
    estimate()
    handling()
    rack()
    wheel()
    package()
