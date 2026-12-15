"""Audit local captures, immutable benchmark, host restoration and release hashes. No game launch."""

from pathlib import Path
import json, hashlib, platform, sys, zipfile
from importlib.metadata import version
import pandas as pd
import numpy as np
from cases import PRIMARY

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "benjamin_balance_20261215"
WORK = ROOT.parents[1]
CAR = WORK / "Benjamin-AC-2027"
OUT = ROOT / "results"


def sha(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(f):
    return json.loads(f.read_text(encoding="utf-8"))


def put(f, d):
    f.write_text(json.dumps(d, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf8")


def manifest(folder, name):
    lines = (folder / name).read_text(encoding="utf8").splitlines()
    entries = {rel: d for d, rel in (line.split("  ", 1) for line in lines)}
    assert len(lines) == len(entries) and entries
    for key, digest in entries.items():
        path = (folder / key).resolve()
        assert folder in path.parents and sha(path) == digest, key
    return len(entries)


def create_hashes(root, files, name):
    lines = [sha(f) + "  " + f.relative_to(root).as_posix() for f in sorted(files)]
    assert len(lines) == len(set(lines))
    (root / name).write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")


def verify_inputs():
    m = read(BASE / "provenance.json")
    expected = read(CAR / "inputs/vehicle.json")["digest"]
    assert m["file_hashes"] == expected
    folders = {
        "workspace": WORK / "BobDyn/BobSim",
        "evaluator": WORK / "analysis_outputs/bobsim_round9_20261129",
    }
    for location, h in expected.items():
        _, src, rel = location.split("/", 2)
        assert sha(folders[src] / rel) == h, location
    for location, h in m["release_files"].items():
        assert sha(CAR / location) == h, location
    x = read(ROOT / "ac/manifest.json")
    ext = read(ROOT / "ac/diagnostic.json")
    assert x["lab_script"] == ext["original_lab_sha256"] and x["app_variant"] == ext["app_sha256"]
    for k in ["engine", "patch", "CSP", "driver_script", "lab_script", "track_grip", "dt_s"]:
        assert x[k] == m["ac_capture"][k], k
    raw = list((ROOT / "runs").glob("*/maneuvers/*.csv"))
    native = list((ROOT / "ac").glob("*.npz"))
    assert len(raw) == 318 and len(native) == 42
    inputs = raw + native + [ROOT / "ac/manifest.json", ROOT / "ac/diagnostic.json"]
    prior = {"archived_" + key: manifest(BASE, key) for key in ["raw.sha256", "SHA256SUMS.txt"]}
    if (ROOT / "raw.sha256").exists():
        assert manifest(ROOT, "raw.sha256") == len(inputs)
    else:
        create_hashes(ROOT, inputs, "raw.sha256")
    prior["benchmark_hashes"] = {
        key: sha(BASE / key) for key in ["provenance.json", "raw.sha256", "SHA256SUMS.txt"]
    }
    d = dict(
        title="Benjamin 2027 power oversteer and differential checks",
        date="2026-12-15",
        base_study=BASE.name,
        benchmark=m["benchmark"],
        bob_image=m["bob_image"],
        sources=m["file_hashes"],
        release=m["release_files"],
        road_scale=m["road_scale"],
        scaled_once=m["scaled_once"],
        capture=x,
        instrumentation=ext,
        baseline=prior,
        sessions=dict(AC_trials=len(native), BobSim_trials=len(raw)),
        Python=platform.python_version(),
        packages={k: version(k) for k in ["numpy", "pandas", "scipy", "pywin32", "lupa"]},
        raw_manifest_sha256=sha(ROOT / "raw.sha256"),
    )
    print(
        "Verified",
        len(inputs),
        "inputs,",
        sum(v for v in prior.values() if isinstance(v, int)),
        "previous entries",
    )
    return d


def installed():
    from ac_inverse import lab, s

    lab.check()
    counts = []
    for path in sorted(s.LOG.glob("session-*")):
        proof = read(path / "restored.json")
        assert proof["car"] == s.ID
        counts.append(len(proof["saved"]))
    assert counts
    for rel, expected in proof["saved"].items():
        path = s.DOC / rel
        assert (sha(path) if path.is_file() else None) == expected, rel
    assert not (s.DOC / "setups" / s.ID).exists() and not s.SESSION.exists()
    assert not any((s.DOC / "replay/temp").glob("*" + s.ID + "*"))
    put(
        OUT / "installation_check.json",
        dict(
            verified_profile_file_counts=counts,
            final_snapshot_verified=True,
            temporary_builds_absent=True,
            no_active_test=True,
            release_paths_verified=len(read(CAR / "out/manifest.json")),
            engine_and_patch_verified=True,
        ),
    )
    print("Install and profile restoration verified", counts)


def csv(name):
    return pd.read_csv(OUT / (name + ".csv"))


def verify_results():
    bench = csv("identical_inputs")
    lock = csv("lock_effects")
    integ = csv("spin_integration")
    tyre = csv("same_state")
    a = csv("against_other")
    b = csv("baseline_repeat")
    v = csv("vertical_budget")
    s = csv("sensitivity")
    t = csv("timing")
    trace = csv("lua_replay")
    assert len(a) == len(csv("events")) == 380 and not a.duplicated(["case", "simulation", "mode"]).any()
    assert len(b) == 14 and b.beta_out_deg_max_diff.max() < 0.0001 and b.yaw_dps_max_diff.max() < 0.001
    assert (
        bench.n.sum() == 314082
        and bench.would_limit_count.sum() == 0
        and bench.max_abs_error_Nm.max() < 1.0e-9
    )
    assert trace.substeps.sum() == 311904 and trace.max_lock_impulse_residual_Nm.max() < 0.0002
    assert trace.max_native_target_miss_rad_s.max() < 0.001
    assert tyre.samples.sum() == 8688 and max(tyre.Fx_N_max.max(), tyre.Fy_N_max.max()) < 0.008
    assert len(v) == 2178 and v.total_less_lateral_N.abs().max() < 3
    assert np.allclose(v.rear_gap_N + v.front_gap_N, v.total_gap_N)
    assert (v.rear_gap_N > 0).all()
    rms = integ.pivot(index="case", columns=["from_steps", "to_steps"], values="rms_lock_Nm")
    assert len(rms) == len(PRIMARY) and (rms[(24, 192)] < 0.003).all()
    assert ((rms[(24, 48)] > rms[(48, 96)]) & (rms[(48, 96)] > rms[(96, 192)])).all()
    assert len(lock) == 3 * len(PRIMARY)
    p = lock.pivot(index="case", columns="AC_mode", values="outer_lock_rms_diff_Nm")
    assert (p.R < p.original).all() and (p.A < p.original).all()
    q = lock[lock.AC_mode == "original"]
    assert (q.rms_diff_equal_speed_Nm < q.outer_lock_rms_diff_Nm).all()
    assert np.allclose(
        lock.yaw_from_dw_Nms + lock.yaw_from_shaft_Nms, lock.bob_minus_ac_clutch_yaw_Nms, atol=1e-7
    )
    pairs = t[t.baseline_gap_ms.notna()]
    assert len(pairs) == 6 and pairs.case.str.endswith("_R").all()
    assert pairs.AC_R_minus_BobSim_ms.notna().all()
    for tag in [
        "original",
        "R",
        "A",
        "Rbefore",
        "Rafter",
        "Rhold",
        "Rhalf",
        "Rself",
        "Rfixed",
        "motor",
        "TBL",
    ]:
        j = s[(s.simulation == "BobSim") & (s["mode"] == tag) & (s.point == "mark")]
        assert len(j) == 1 and j.n.iloc[0] == 12
        if tag in ["R", "A", "Rafter", "Rhold", "Rhalf", "Rfixed", "TBL"]:
            assert j.improved.iloc[0] == 12
    casepoints = csv("points")
    f = casepoints[(casepoints["mode"] == "original") & (casepoints.point == "mark")]
    assert len(f) == 24 and (f.min_Fz_N < 197).all()
    res = dict(
        conditions=len(PRIMARY),
        bob_reruns=318,
        ac_reruns=42,
        matched_configurations=len(a),
        baseline_repeats=len(b),
        max_repeat_beta_deg=float(b.beta_out_deg_max_diff.max()),
        max_repeat_yaw_dps=float(b.yaw_dps_max_diff.max()),
        common_lock_states=int(bench.n.sum()),
        replayed_substeps=int(trace.substeps.sum()),
        max_same_state_lock_error_Nm=float(bench.max_abs_error_Nm.max()),
        max_lock_impulse_error_Nm=float(trace.max_lock_impulse_residual_Nm.max()),
        max_rms_at_24_vs_192_steps_Nm=float(rms[(24, 192)].max()),
        max_native_spin_miss_rad_s=float(trace.max_native_target_miss_rad_s.max()),
        mean_rms_lock_Nm=float(p.original.mean()),
        mean_rms_lock_AC_on_Bob_rear_Nm=float(p.R.mean()),
        mean_rms_equal_dw_Nm=float(q.rms_diff_equal_speed_Nm.mean()),
        mean_rms_equal_shaft_Nm=float(q.rms_diff_equal_input_Nm.mean()),
        observed_right_pairs=len(pairs),
        mean_delay_AC_ms=float(pairs.baseline_gap_ms.mean()),
        mean_delay_AC_on_Bob_rear_ms=float(pairs.AC_R_minus_BobSim_ms.mean()),
        load_gap_less_lateral_rms_N=float(np.sqrt((v.total_less_lateral_N**2).mean())),
        same_tire_inputs=int(tyre.samples.sum()),
        signed_inclination_outside=int(tyre.outside_ia.sum()),
        max_Fx_N=float(tyre.Fx_N_max.max()),
        max_Fy_N=float(tyre.Fy_N_max.max()),
    )
    put(OUT / "audit.json", res)
    print(
        "Verified torque, loads, tire forces, baseline repeats, timing, finite horizons and sample counts"
    )


def seal():
    files = [
        p for p in ROOT.iterdir() if p.suffix in [".md", ".lua", ".ps1", ".py", ".html", ".json", ".sha256"]
    ]
    files += (
        list(OUT.glob("*.csv"))
        + list(OUT.glob("*.json"))
        + [ROOT / "ac/manifest.json", ROOT / "ac/diagnostic.json"]
    )
    assert all(
        ROOT / f in files
        for f in ["README.md", "Diagnosis.html", "provenance.json", "raw.sha256", "Rebuild.ps1"]
    )
    assert read(OUT / "browser_check.json")["report_sha256"] == sha(ROOT / "Diagnosis.html")
    create_hashes(ROOT, files, "SHA256SUMS.txt")
    assert manifest(ROOT, "SHA256SUMS.txt") == len(files)
    files.append(ROOT / "SHA256SUMS.txt")
    out = ROOT / "Diagnostic.zip"
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
        for f in sorted(files):
            z.write(f, f.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
        for f in files:
            assert hashlib.sha256(z.read(f.relative_to(ROOT).as_posix())).hexdigest() == sha(f)
    print(len(files), "archive members verified", out.stat().st_size)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    if "--check" in sys.argv:
        verify_inputs()
        print(manifest(ROOT, "SHA256SUMS.txt"), "sealed outputs verified")
    elif "--seal" in sys.argv:
        verify_results()
        seal()
    else:
        d = verify_inputs()
        if "--live" in sys.argv:
            installed()
        if "--inputs" not in sys.argv:
            verify_results()
            put(ROOT / "provenance.json", d)
