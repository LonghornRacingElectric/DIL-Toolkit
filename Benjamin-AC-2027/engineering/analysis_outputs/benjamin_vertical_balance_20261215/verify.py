"""Verify the active source snapshots and report numerical checks without writing to either simulator."""

import json, hashlib, platform, sys
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
W = ROOT.parents[1]
B = W / "BobDyn/BobSim"
A = W / "Benjamin-AC-2027"
S = ROOT.parent / "benjamin_balance_20261215"
D = ROOT.parent / "benjamin_power_cause_20261215"
OUT = ROOT / "results"


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def put(p, z):
    p.write_text(json.dumps(z, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf8")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(root, name):
    items = (root / name).read_text(encoding="utf8").splitlines()
    for line in items:
        digest, path = line.split("  ", 1)
        assert root in (root / path).resolve().parents
        assert sha(root / path) == digest, path
    return len(items)


def inputs():
    base = read(S / "provenance.json")
    mapdir = {"workspace": B, "evaluator": W / "analysis_outputs/bobsim_round9_20261129"}
    files = {}
    for name, h in base["file_hashes"].items():
        _, folder, item = name.split("/", 2)
        path = mapdir[folder] / item
        assert sha(path) == h, path
        files[path.relative_to(W).as_posix()] = h
    for name, h in base["release_files"].items():
        path = A / name
        assert sha(path) == h, path
        files[path.relative_to(W).as_posix()] = h
    for name in [
        "checks/capture.lua",
        "checks/rack.py",
        "results/runs/final/manifest.json",
        "results/runs/final/compliance.npz",
        "docs/Calibration.md",
    ]:
        p = A / name
        files[p.relative_to(W).as_posix()] = sha(p)
    for path in [S / "raw.sha256", S / "SHA256SUMS.txt", D / "SHA256SUMS.txt"]:
        files[path.relative_to(W).as_posix()] = sha(path)
    for name, h in read(A / "out/manifest.json").items():
        f = A / "out/assettocorsa" / name
        assert (A / "out").resolve() in f.resolve().parents
        assert sha(f) == h, name
        if name.endswith(".ini") or name.endswith(".lua"):
            files[f.relative_to(W).as_posix()] = h
    p = A / "out/assettocorsa/content/cars/lhre_benjamin27_r20/data/script.lua"
    assert (
        sha(p)
        == base["ac_capture"]["driver_script"]
        == read(A / "results/runs/final/manifest.json")["driver_script"]
    )
    assert read(A / "inputs/vehicle.json")["aero_enabled"] == False
    assert base["bob_image"] == read(A / "inputs/source.json")["image"]
    checks = {
        "primary_captures": verify(S, "raw.sha256"),
        "primary_study": verify(S, "SHA256SUMS.txt"),
        "diagnosis": verify(D, "SHA256SUMS.txt"),
    }
    print("Verified input hashes", checks, len(files))
    return dict(
        benchmark=base["benchmark"],
        analysis_date="2026-12-15",
        AC=base["ac_capture"]["AC"],
        CSP=base["ac_capture"]["CSP"],
        docker_image=base["bob_image"],
        sources=files,
        verified_entries=checks,
        data_note="Recorded AC sessions only. No instance of AC was run for this analysis. No physics edits to either installation.",
        host={
            "python": platform.python_version(),
            **{p: version(p) for p in ["numpy", "pandas", "pywin32"]},
        },
    )


def results(check_only=False):
    def frame(k):
        return pd.read_csv(OUT / (k + ".csv"))

    static = frame("static_test")
    parked = frame("parked_ac")
    steady = frame("paired_steady")
    ac = frame("ac_steady")
    yaw = frame("ac_roll")
    tmp = frame("dynamic")
    tx = frame("longitudinal")
    assert len(steady) == 144 and len(ac) == 192 and len(yaw) == 192 and len(tmp) == 47
    assert len(static) == 2 and len(parked) == 4
    assert np.isclose(static.pitch_moment_Nm.iloc[0], -static.expected_gravity_moment_Nm.iloc[0])
    assert parked.error_rear_N.abs().max() < 0.1
    assert (steady.bob_load_in & steady.ac_load_in).sum() == 41 and steady.both_under_one_g.sum() == 24
    assert (steady.bob_delta_N < 0).all() and steady.ac_delta_N.abs().max() < 0.5
    assert (
        steady.bob_delta_N
        + steady.projected_lateral_N
        + steady.projected_longitudinal_N
        + steady.normal_projection_N
    ).abs().max() < 1e-5
    assert abs(steady.normal_N_bob - steady.mf_sum_N).max() < 1e-7
    assert abs(steady.compression_sum_N - steady.mf_sum_N).max() < 1e-7
    assert steady.archive_max_change_N.max() < 0.001 and steady.dPz_N.abs().max() < 1e-5
    assert tmp.loc[tmp.model == "AC", "with_script_N"].abs().max() < 0.2
    assert tmp.loc[tmp.model == "AC off", "mean_force_error_N"].abs().max() < 0.1
    assert ac.with_script_N.abs().max() < 0.15
    assert yaw.lateral_closure_N.abs().max() < 0.5 and yaw.remaining_Nm.abs().max() < 5
    s = tmp[tmp.group == "pickup"]
    db = s.query("model=='BobSim'")
    da = s.query("model=='AC'")
    assert len(da) == len(db) == 12
    assert np.abs(db.direct_mean_error_N - db.mean_force_error_N).max() < 0.001
    assert (db.mean_force_error_N < -50).all() and (da.mean_force_error_N > -7).all()
    assert (db.weak_error_N < -40).all() and (da.weak_error_N > -9).all()
    assert len(list((ROOT / "raw").glob("*.csv"))) == 20
    q = tx[tx.regime.eq("power")]
    assert q.pitch_span_deg.max() < 0.02
    scale = -steady.bob_delta_N / steady.lat_g_bob**2
    d = dict(
        mass_kg=read(A / "inputs/vehicle.json")["mass"],
        target_weight_N=float(static.normal_N.iloc[0]),
        stationary_AC_rear_N=float(parked.rear_N.iloc[0]),
        stationary_BobSim_rear_N=float(static.rear_N.iloc[1]),
        specified_rear_N=float(static.specified_rear_N.iloc[0]),
        nominal_BobSim_pitch_Nm=float(static.pitch_moment_Nm.iloc[0]),
        steady_pairs=len(steady),
        load_range_pairs=int(steady.loads_inside.sum()),
        rates_mps=[10, 16, 22],
        bob_nominal_rear_error_N=float(static.rear_N.iloc[1] - static.specified_rear_N.iloc[0]),
        ac_max_steady_abs_N=steady.ac_delta_N.abs().max(),
        ac_steady_mae_N=steady.ac_delta_N.abs().mean(),
        bob_max_steady_abs_N=steady.bob_delta_N.abs().max(),
        bob_steady_mae_N=steady.bob_delta_N.abs().mean(),
        bob_steady_worst_inload_N=steady[steady.loads_inside].bob_delta_N.abs().max(),
        min_shortfall_over_g2_N=scale.min(),
        max_shortfall_over_g2_N=scale.max(),
        bob_max_archive_change_N=steady.archive_max_change_N.max(),
        bob_max_remaining_after_y_N=(steady.bob_delta_N + steady.projected_lateral_N).abs().max(),
        AC_script_roll_pct=yaw.loc[yaw.group.eq("curve"), "script_relative_pct"].mean(),
        AC_max_lateral_balance_error_N=yaw.lateral_closure_N.abs().max(),
        AC_holds_off=len(ac[ac.group.eq("offhold")]),
        AC_off_dynamic_runs=len(tmp[tmp.model.eq("AC off")]),
        AC_off_dynamic_worst_N=tmp[tmp.model.eq("AC off")].mean_force_error_N.abs().max(),
        AC_average_pickup_N=da.mean_force_error_N.mean(),
        bob_average_pickup_N=db.mean_force_error_N.mean(),
        AC_script_included_average_N=da.with_script_N.mean(),
        AC_average_script_N=da.mean_script_force_N.mean(),
        AC_rear_less_pitch_estimate_N=q[q.model.eq("AC")].rear_minus_nominal_N.mean(),
        bob_rear_less_pitch_estimate_N=q[q.model.eq("BobSim")].rear_minus_nominal_N.mean(),
        peak_pitch_span_deg=q.pitch_span_deg.max(),
        AC_rear_steering_screen_samples=len(q[q.model.eq("AC")]),
        bob_max_solver_vs_integrated_error_N=abs(db.direct_mean_error_N - db.mean_force_error_N).max(),
    )
    if check_only:
        assert d == read(OUT / "audit.json")
    else:
        put(OUT / "audit.json", d)
    print("Verified steady, moving, force-path, pitch, roll and alternate-position checks")


def seal():
    assert read(OUT / "browser_check.json")["report_sha256"] == sha(ROOT / "Load-balance.html")
    assert all(
        (ROOT / k).exists()
        for k in [
            "README.md",
            "Methods.md",
            "Rebuild.ps1",
            "results/audit.json",
            "provenance.json",
            "Load-balance.html",
        ]
    )
    files = sorted(
        [p for p in ROOT.iterdir() if p.suffix in [".py", ".ps1", ".md", ".json", ".html", ".template"]]
        + list(OUT.glob("*.*"))
        + list((ROOT / "raw").glob("*.csv"))
    )
    f = ROOT / "SHA256SUMS.txt"
    f.write_text(
        "".join(sha(p) + "  " + p.relative_to(ROOT).as_posix() + "\n" for p in files),
        encoding="utf8",
        newline="\n",
    )
    print("Verified local study", verify(ROOT, f.name), "files")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    if "--check" in sys.argv:
        print("Sealed outputs", verify(ROOT, "SHA256SUMS.txt"))
    prev = inputs()
    if (ROOT / "provenance.json").exists():
        assert prev["sources"] == read(ROOT / "provenance.json")["sources"]
    if "--inputs" not in sys.argv:
        results("--check" in sys.argv)
        if "--check" not in sys.argv:
            put(ROOT / "provenance.json", prev)
        if "--seal" in sys.argv:
            seal()
