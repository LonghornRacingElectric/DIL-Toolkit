"""Offline release integrity. Reads the build, evidence and source files only."""

from pathlib import Path
import sys, re, hashlib, json, zipfile, ast, base64
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "tools"), str(root)]
from common import ROOT, CAR, TRACK, INPUT, RESULT, SRC, sha, dump, ID, PAD, P
from build import manifest
from score import folder, get, ac, bob, at_reference, DYNAMIC, EXTRAS, controls
import assemble


def payload():
    out = ROOT / "out"
    pkg = out / "Benjamin-2027-R20-AC.zip"
    assert sha(pkg) == (out / "SHA256SUMS.txt").read_text().split()[0]
    tree = manifest(out / "assettocorsa")
    assert tree == json.loads((out / "manifest.json").read_text())
    with zipfile.ZipFile(pkg) as z:
        assert not z.testzip() and sorted(z.namelist()) == sorted(tree)
        for k, h in tree.items():
            assert k.startswith(
                ("content/cars/" + ID + "/", "content/tracks/" + PAD + "/")
            )
            assert hashlib.sha256(z.read(k)).hexdigest() == h
            if k.endswith(".lua"):
                data = z.read(k)
                for marker in [
                    "B27_Session",
                    "B27_Physics",
                    "overrideCarControls",
                    "writeMemoryMappedFile",
                    "tryToRestartSession",
                    "trySimKeyPressCommand",
                    "B27_validation",
                    "SharedNamespace",
                    "guidance.lua",
                ]:
                    assert marker.encode() not in data
    assert (CAR / "data/script.lua").read_text(
        "utf8"
    ).strip() == assemble.make().strip()
    assert (CAR / "extension/dashboard.lua").read_bytes() == (
        SRC / "dashboard.lua"
    ).read_bytes()
    assert (CAR / "skins/27_ember/preview.jpg").read_bytes() == (
        ROOT / "assets/preview.jpg"
    ).read_bytes()
    assert not (CAR / "data.acd").exists()
    for f in (CAR / "ui/ui_car.json", TRACK / "ui/ui_track.json"):
        assert "Benjamin" in json.loads(f.read_text("utf8"))["name"]
    return dict(
        zip_sha256=sha(pkg),
        payload_files=len(tree),
        physics_sha256=sha(CAR / "data/script.lua"),
        display_sha256=sha(SRC / "dashboard.lua"),
    )


def traces(proof):
    manifests = {}
    recordings = {}
    for tag in ("final", "final_raw", "final_mirror", "additional"):
        path = folder(tag)
        m = json.loads((path / "manifest.json").read_text())
        assert (
            m["driver_script"] == proof["physics_sha256"]
            and m["lab_script"] != m["driver_script"]
        )
        body = (CAR / "data/script.lua").read_text("utf8")
        instrumented = body + "\n" + (ROOT / "checks/capture.lua").read_text("utf8")
        if tag == "additional":
            instrumented = instrumented.replace(
                "local function logFrame",
                (ROOT / "checks/guidance.lua").read_text("utf8")
                + "\nlocal function logFrame",
            ).replace(
                "  run(dt)\n  driverOriginal(dt)",
                "  run(dt)\n  if ok then supplemental(sh.x,dt) end\n  driverOriginal(dt)",
            )
        assert (
            hashlib.sha256((instrumented.strip() + "\n").encode()).hexdigest()
            == m["lab_script"]
        )
        assert m["app_id"] == ID and m["track_id"] == PAD
        assert all(sha(ROOT / k) == v for k, v in m["sources"].items())
        assert manifest(CAR / "data") == m["vehicle_files"]
        assert abs(m["dt_s"] - 0.003) < 1e-8
        manifests[tag] = sha(path / "manifest.json")
        n = 0
        for npz in path.glob("*.npz"):
            with np.load(npz, allow_pickle=False) as rec:
                x = rec["x"]
                assert x.ndim == 2 and x.shape[1] == 160 and len(x) > 100
                assert np.isfinite(x).all() and np.all(np.diff(x[:, 0]) == 1)
                assert abs(x[:, 2] - 0.003).max() < 1e-7
                if "pre" in rec:
                    a = ac(tag, npz.stem)
                    y = x[int(rec["pre"]) :]
                    assert len(a) == len(y)
                    assert np.array_equal(a.frame, y[:, 0])
                    assert np.allclose(a.speed_mps * 3.6, y[:, 8], atol=1e-5)
                    assert np.allclose(a.gas, y[:, 4], atol=1e-6)
                    assert np.allclose(a.brake, y[:, 5], atol=1e-6)
                    assert np.allclose(a.hand_deg, -120 * y[:, 6], atol=1e-5)
                    assert np.allclose(a.correlation, int(tag != "final_raw"))
                    if "paired" in a:
                        assert np.allclose(a.paired, int(tag == "final_mirror"))
                    assert np.allclose(a.practice, int(npz.stem == "practice"))
                    if npz.stem not in EXTRAS:
                        r = bob(npz.stem)
                        aligned = at_reference(a, r)
                        keys = ["gas", "brake"]
                        if not npz.stem.startswith("lane_"):
                            keys.append("hand_deg")
                        assert abs(aligned[keys] - r[keys]).to_numpy().max() < 2e-4
                n += 1
        recordings[tag] = n
    assert recordings == dict(final=80, final_raw=6, final_mirror=5, additional=9)
    events = controls("final", DYNAMIC + EXTRAS)
    assert (
        events.peak_force_error_N.max() == 0 and events.delivered_pairs.sum() == 108368
    )
    detail = RESULT / "scores"
    assert len(get(detail / "construction.csv")) == 46
    assert len(get(detail / "turns.csv")) == 20
    assert len(get(detail / "circle.csv")) == 31
    assert len(get(detail / "lane.csv")) == 2
    assert len(get(detail / "forces_only.csv")) == 20
    assert len(get(detail / "default_transient.csv")) == len(DYNAMIC)
    tests = json.loads((RESULT / "kernel_check.json").read_text())
    assert tests["script_sha256"] == proof["physics_sha256"]
    assert tests["grid"] == sha(INPUT / "r20.csv") and tests["input_npz"] == sha(
        INPUT / "r20_check.npz"
    )
    for run in tests["component_tests"]:
        fields = [run[k] for k in ("grid", "inside", "edge", "negative_camber")]
        assert sum(row["count"] for row in fields) == 26912
        assert max(max(row["max_abs_Fx_Fy_Mx_My_Mz"]) for row in fields) < 1e-7
    for case, n in [("driver", 15), ("circuit", 5)]:
        record = json.loads((RESULT / (case + "_check.json")).read_text())
        assert (
            record["script_sha256"] == proof["physics_sha256"]
            and record["dash_sha256"] == proof["display_sha256"]
        )
        assert record["instrumented_car"] is False and len(record["samples"]) == n
        assert (
            len(record["audio_events"]) == 5
            and "turning true" in record["audio_events"][-1]
        )
        assert sum("valid=true" in msg for msg in record["audio_events"]) == 4
    return dict(
        manifests=manifests,
        recordings=recordings,
        planar_force_checks=int(events.delivered_pairs.sum()),
        peak_delivery_error_N=float(events.peak_force_error_N.max()),
        evidence_files=manifest(RESULT / "runs"),
    )


def viewer():
    h = (ROOT / "docs/Validation.html").read_text("utf8")
    assert "%%" not in h and "<script src=" not in h and "fetch(" not in h
    data = json.loads(h.split('id="dataset">', 1)[1].split("</script>", 1)[0])
    assert len(data["runs"]) == 22
    assert len(data["steady"]["simple"]) == len(data["steady"]["turns"]) == 20
    assert sum(q[8] for q in data["steady"]["circle"]) == 22
    assert sum(len(x) for x in data["tires"].values()) == 6072
    contacts = json.loads((RESULT / "scores/contact.json").read_text())
    assert data["contact"] == contacts
    assert sum(z["n"] for z in contacts if z["name"] == "all") == 108368
    c = next(
        z for z in contacts if z["name"] == "all" and z["group"] == "declared_domain"
    )
    assert c["n"] == 56383 and c["Fx_N_RMS"] < 0.071 and c["Fy_N_RMS"] < 0.018
    check = json.loads((INPUT / "contact_sources.json").read_text())
    assert sha(INPUT / "contact_targets.npz") == check["npz"]
    assert sha(ROOT / "tools/contact_targets.py") == check["method"]
    assert all(sha(folder("final") / f) == s for f, s in check["inputs"].items())
    proof = json.loads((INPUT / "refinement/method.json").read_text())
    assert all(sha(ROOT / "tools" / f) == s for f, s in proof["files"].items())
    conv = data["convergence"]
    assert [r["step_ms"] for r in conv] == [1, 0.5, 0.25, 0.125]
    assert np.ptp([r["offset_75_m"] for r in conv[1:]]) < 1e-6
    for name, r in data["runs"].items():
        for q in ("r", "x", "raw", "direct", "mirror", "original"):
            if q in r:
                assert r[q]["time_s"] == r["r"]["time_s"], name
                assert all(
                    len(values) == len(r[q]["time_s"]) for values in r[q].values()
                )
        if name != "compliance":
            actual = ac("additional" if name.startswith("lane_") else "final", name)
            frame = bob(name)
            for code, model in (
                ("r", "transient"),
                ("original", "original"),
                ("direct", "direct"),
            ):
                if code not in r:
                    continue
                base = frame if code == "r" else bob(name, model)
                for k, values in r[code].items():
                    assert np.max(abs(base[k].to_numpy() - values)) <= 5.01e-4, (
                        name,
                        k,
                        code,
                    )
            x = at_reference(actual, frame)
            for k, values in r["x"].items():
                assert np.max(abs(x[k].to_numpy() - values)) <= 5.01e-4, k
    for f in (ROOT / "assets/preview.jpg", ROOT / "docs/Benjamin-EV.wav"):
        assert base64.b64encode(f.read_bytes()).decode() in h
    return dict(
        views=len(data["runs"]), report_sha256=sha(ROOT / "docs/Validation.html")
    )


if __name__ == "__main__":
    for path in [
        *ROOT.glob("*.py"),
        *(ROOT / "tools").glob("*.py"),
        *(ROOT / "checks").glob("*.py"),
    ]:
        ast.parse(path.read_text("utf8"), filename=str(path))
    proof = payload()
    proof.update(traces(proof))
    proof.update(viewer())
    proof["input_hashes"] = manifest(INPUT)
    proof["score_hashes"] = manifest(RESULT / "scores")
    dump(RESULT / "verification.json", proof)
    print(
        "OK",
        proof["payload_files"],
        "files,",
        sum(proof["recordings"].values()),
        "recordings,",
        proof["views"],
        "views",
    )
    print("Physics", proof["physics_sha256"])
    print("Package", proof["zip_sha256"])
