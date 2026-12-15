"""Recreate the driver package, run tables and report in a private temporary folder.

No AC, CSP, Docker or account required. Uses only the logs and frozen inputs.
The game session module is imported for its coordinate transforms. No session,
live control, shared memory or driver profile is opened.
"""

from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TAGS = ["final", "final_raw", "final_mirror", "additional"]


def export():
    """In a throwaway copy, regenerate CSV histories directly from recorded floats."""
    assert (ROOT / ".rebuild").is_file()
    import numpy as np
    import pandas as pd
    from dynamic import table
    from holds import extract, BATCHES

    total = 0
    for tag in TAGS:
        here = ROOT / "results/runs" / tag
        grouped = {}
        for binary in sorted(here.glob("*.npz")):
            with np.load(binary, allow_pickle=False) as run:
                total += 1
                n = binary.stem
                if n == "compliance":
                    continue
                if "pre" in run:
                    pos = int(run["pre"])
                    x = run["x"]
                    df = table(x, pos)
                    if tag != "additional":
                        df["paired"] = x[pos:, 14]
                    df.to_csv(
                        binary.with_suffix(".csv"), index=False, float_format="%.9g"
                    )
                else:
                    group, i = n.rsplit("_", 1)
                    v, hand = float(run["v"]), run["hand"].tolist()
                    if group != "circle":
                        if (v, hand) != BATCHES[int(i)]:
                            raise ValueError(n)
                    entries = extract(
                        run["x"], v, hand, float(run["delay"]), float(run["period"])
                    )
                    for row in entries:
                        if group != "simple":
                            row["source"] = n
                    grouped.setdefault(group, []).extend(entries)
        for group, rows in grouped.items():
            pd.DataFrame(rows).to_csv(
                here / (group + ".csv"), index=False, float_format="%.10g"
            )
    assert total == 100
    print("Regenerated tables from", total, "archived recordings", flush=True)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def replay():
    if not __debug__ or os.getenv("PYTHONOPTIMIZE"):
        raise RuntimeError(
            "Use Python without -O or PYTHONOPTIMIZE, checks require assertions."
        )
    with tempfile.TemporaryDirectory(prefix="Benjamin-27-") as name:
        out = Path(name)
        (out / ".rebuild").write_text("temporary local analysis")
        ignore = shutil.ignore_patterns("*.pyc", "__pycache__", ".ruff_cache")
        for d in ["tools", "checks", "src", "inputs", "assets"]:
            shutil.copytree(ROOT / d, out / d, ignore=ignore)
        for k in ["docs", "results/scores", "tmp"]:
            (out / k).mkdir(parents=True)
        for k in [
            "build.py",
            "results/driver_check.json",
            "results/circuit_check.json",
            "results/scores/calibration_trials.csv",
        ]:
            shutil.copyfile(ROOT / k, out / k)
        for group in TAGS:
            key = Path("results/runs") / group
            (out / key).mkdir(parents=True)
            for f in [*(ROOT / key).glob("*.npz"), ROOT / key / "manifest.json"]:
                shutil.copyfile(f, out / key / f.name)
        env = os.environ.copy()
        env.pop("B27_CONTENT", None)
        env.update(
            BB_AC=str(out / "absent"),
            BB_DOC=str(out / "absent"),
            BB_TMP=str(out / "tmp"),
            PYTHONIOENCODING="utf-8",
            PYTHONDONTWRITEBYTECODE="1",
        )
        steps = [
            "build.py",
            "checks/replay.py --export",
            "checks/bounce.py final",
            "checks/rack.py final",
            "checks/tires.py",
            "checks/contact.py",
            "checks/construction.py final",
            "tools/score.py final",
            "checks/extra.py score",
            "tools/listen.py",
            "tools/report.py",
            "checks/release.py",
        ]
        # Only the analysis part of threshold.py is used on these archived runs.
        # It can never start a live test in this sandbox.
        assert len(list((out / "results/runs/final").glob("edge*.npz"))) == 13
        steps.insert(4, "checks/threshold.py final")
        for operation in steps:
            print("Running", operation, flush=True)
            p = subprocess.run(
                [sys.executable, *operation.split()],
                cwd=out,
                env=env,
                text=True,
                encoding="utf-8",
                capture_output=True,
            )
            if p.returncode:
                print(p.stdout, p.stderr)
                p.check_returncode()
        # Do not treat the copied sources, raw measurements or historical
        # development summary as newly generated evidence.
        outputs = []
        for folder in ["out", "docs", "results"]:
            for x in (out / folder).rglob("*"):
                if (
                    not x.is_file()
                    or x.suffix == ".npz"
                    or x.name
                    in {
                        "driver_check.json",
                        "circuit_check.json",
                        "calibration_trials.csv",
                    }
                ):
                    continue
                if x.name == "manifest.json" and "runs" in x.parts:
                    continue
                outputs.append(x.relative_to(out))
        differences = [
            p.as_posix()
            for p in outputs
            if not (ROOT / p).is_file() or sha(ROOT / p) != sha(out / p)
        ]
        if differences:
            raise RuntimeError(
                "Regenerated files differ from the archive: " + ", ".join(differences)
            )
        print(
            "OK. Rebuilt",
            len(outputs),
            "files byte for byte, including the ZIP, scores and viewer.",
        )
        print("Verified 100 raw recordings. No live game or controller was used.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--export"]:
        export()
    elif sys.argv[1:]:
        raise SystemExit("Usage: python checks/replay.py")
    else:
        replay()
