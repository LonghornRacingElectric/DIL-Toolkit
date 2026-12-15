"""Package derived telemetry and the study code. Never traverse or ship game files or profile backups."""

import argparse, hashlib, platform, json, subprocess, zipfile
from importlib.metadata import version, PackageNotFoundError
import pandas as pd
import numpy as np
import scipy
from samples import HERE, AC, BOB, CAR, RESULT, DATA, V


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_live():
    import ac_lab

    ac_lab.check()
    s = ac_lab.s
    records = []
    for folder in sorted(s.LOG.glob("session-*")):
        if not folder.is_dir():
            continue
        manifest = folder / "restored.json"
        assert manifest.exists()
        proof = read(manifest)
        assert proof["car"] == s.ID
        records.append(len(proof["saved"]))
    assert records
    for name, expected in proof["saved"].items():
        actual = s.DOC / name
        assert (sha(actual) if actual.is_file() else None) == expected, name
    assert not any((s.DOC / "replay/temp").glob("*" + s.ID + "*"))
    assert not (s.DOC / "setups" / s.ID).exists()
    assert not s.SESSION.exists()
    d = dict(
        sessions=len(records),
        restored_path_counts=records,
        last_snapshot_verified=True,
        live_test_paths_clear=True,
        pad_and_driver_hashes_verified=True,
        preserved_release_files=len(read(CAR / "out/manifest.json")),
    )
    (RESULT / "installation_check.json").write_text(json.dumps(d, indent=2) + "\n")
    print("AC check", d)


def package_version(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def package():
    proof = read(CAR / "inputs/source.json")
    report = HERE / "Report.html"
    assert sha(report) == read(RESULT / "ui_test.json")["report_sha256"]
    assert (
        read(RESULT / "ui_test.json")["verified_downloads"]
        == read(RESULT / "audit.json")["open_loop_pairs"]
    )
    root = HERE.parents[1]
    bob = root / "BobDyn/BobSim"
    mapping = {"workspace": bob, "evaluator": root / "analysis_outputs/bobsim_round9_20261129"}
    for name, digest in V["digest"].items():
        _, project, item = name.split("/", 2)
        assert sha(mapping[project] / item) == digest
    recording = read(AC / "manifest.json")
    auxiliary = [
        "tools/scenes.py",
        "tools/reference.py",
        "tools/maneuvers.py",
        "tools/targets.py",
        "tools/common.py",
        "checks/drive.py",
        "checks/dynamic.py",
        "checks/holds.py",
        "checks/session.py",
        "checks/run.py",
        "checks/BenjaminBench27.lua",
        "inputs/source.json",
        "inputs/road_parameters.json",
        "inputs/vehicle.json",
        "out/manifest.json",
    ]
    provenance = dict(
        title="Benjamin 2027 | AC and BobSim handling",
        benchmark="Coupled reduced 14 DOF plus transient R20, motor and LSD. No aero.",
        bob_head_for_context=subprocess.check_output(
            ["git", "-C", str(bob), "rev-parse", "HEAD"], text=True
        ).strip(),
        source_note="The file hashes identify the working inputs. Git HEAD alone does not prove their content.",
        bob_image=proof["image"],
        file_hashes=V["digest"],
        road_scale=proof["grip_factor"],
        scaled_once=proof["scaled_once"],
        release_files={name: sha(CAR / name) for name in auxiliary},
        ac_capture=recording,
        host_packages={
            "Python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "playwright": package_version("playwright"),
            "pywin32": package_version("pywin32"),
        },
        raw_note="AC NPZ files and BobSim source runs remain in the workspace. The ZIP includes common-grid CSV files, analysis tables, methods and code.",
        report_sha256=sha(report),
    )
    (HERE / "provenance.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    captures = sorted(AC.glob("*.npz")) + sorted(BOB.rglob("*.csv"))
    ledger = lambda files: "".join(sha(p) + "  " + p.relative_to(HERE).as_posix() + "\n" for p in files)
    (HERE / "raw.sha256").write_text(ledger(captures), encoding="ascii")
    # Include only named source, documentation, physics telemetry, and derived results.
    files = [
        HERE / x
        for x in [
            "README.md",
            "Methods.md",
            "Reproduction.md",
            "Channels.md",
            "raw.sha256",
            "provenance.json",
            "ac/manifest.json",
        ]
    ]
    files += sorted(HERE.glob("*.py")) + sorted(HERE.glob("*.ps1"))
    files += [HERE / "report" / name for name in ["app.js", "style.css", "template.html"]]
    files += sorted(RESULT.glob("*.csv")) + sorted(RESULT.glob("*.json")) + sorted(DATA.glob("*.csv"))
    assert len(files) == len(set(files))
    assert all(p.is_file() and HERE.resolve() in p.resolve().parents for p in files)
    sums = ledger(files)
    for p in files:
        if p.suffix.lower() in (".md", ".json", ".py", ".ps1", ".js", ".html"):
            text = p.read_text(encoding="utf8")
            assert (
                chr(92) + "users" + chr(92) not in text.lower() and "steam" + "id=" not in text.lower()
            ), p.name
    dest = HERE / "Telemetry.zip"
    with zipfile.ZipFile(
        dest.with_suffix(".part"), "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as z:
        for p in files:
            z.write(p, p.relative_to(HERE).as_posix())
        z.writestr("contents.sha256", sums)
    with zipfile.ZipFile(dest.with_suffix(".part")) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(files) + 1
        for line in z.read("contents.sha256").decode("utf8").splitlines():
            sig, rel = line.split("  ", 1)
            assert hashlib.sha256(z.read(rel)).hexdigest() == sig
    dest.with_suffix(".part").replace(dest)
    (HERE / "SHA256SUMS.txt").write_text(ledger([report, dest]) + sums, encoding="utf-8")
    print(
        "Checked",
        len(files),
        "source and data files,",
        len(captures),
        "raw records,",
        round(dest.stat().st_size / 1.0e6, 2),
        "MB compressed",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--live", action="store_true", help="Also check installed files and restored profile after capture"
    )
    args = ap.parse_args()
    if args.live:
        verify_live()
    package()
