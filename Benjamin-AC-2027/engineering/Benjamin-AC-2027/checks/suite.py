"""Reproducible AC integration checks, only for an already-open isolated lab session."""

from dynamic import *
from score import DYNAMIC, EXTRAS, folder
import assemble, holds, threshold, bounce, rack


def metadata(lab, tag):
    root = folder(tag)
    root.mkdir(exist_ok=True, parents=True)
    script = CAR / "data/script.lua"
    assert script.read_text("utf8").strip() == assemble.make().strip()
    check = ROOT / "checks/capture.lua"
    expected = script.read_text("utf8") + "\n" + check.read_text("utf8")
    assert (DEST / "data/script.lua").read_text("utf8").strip() == expected.strip()
    assert read()["pid"] in sessions() and not read()["driver"]
    assert abs(lab.p[2] - 0.003) < 1.0e-6
    settings = {
        key: sha(ROOT / key)
        for key in [
            "src/calibration.json",
            "src/r20.lua",
            "src/vehicle.lua",
            "tools/scenes.py",
            "tools/reference.py",
            "tools/maneuvers.py",
            "tools/compliance.py",
            "checks/capture.lua",
            "checks/BenjaminBench27.lua",
            "checks/dynamic.py",
            "checks/drive.py",
            "checks/holds.py",
            "checks/run.py",
        ]
    }
    summary = dict(
        AC="Assetto Corsa 64 bit",
        CSP="0.2.11.0",
        app_id=ID,
        track_id=PAD,
        patch=sha(GAME / "dwrite.dll"),
        engine=sha(GAME / "acs.exe"),
        lab_script=sha(DEST / "data/script.lua"),
        driver_script=sha(script),
        sources=settings,
        dt_s=float(lab.p[2]),
        vehicle_files={k.name: sha(k) for k in sorted((CAR / "data").glob("*"))},
        air_C=20,
        road_C=20,
        track_grip=1.0,
        input="unfiltered controller in isolated solo practice",
        procedure="Each attempt starts from rest. The pre-roll PI control disconnects at t = 0 for all open-loop cases.",
    )
    path = root / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != summary:
        raise ValueError("Build has changed. Use a new result folder.")
    dump(path, summary)
    print("Manifest ready", tag, summary["driver_script"], flush=True)


def main(label, groups):
    lab = ready()
    metadata(lab, label)
    for group in groups or ["dynamic", "threshold", "compliance", "turns", "circle", "off", "compare"]:
        print("TEST", label, group, flush=True)
        if group == "dynamic":
            for name in DYNAMIC + EXTRAS:
                if not (folder(label) / (name + ".npz")).exists():
                    run_case(label, name, lab, save_raw=True, practice=name == "practice")
            reset(lab)
        elif group == "threshold":
            threshold.main(label)
        elif group == "compliance":
            bounce.main(label)
        elif group in ["turns", "circle", "off"]:
            holds.main(label, group)
            if group == "turns":
                rack.run(folder(label))
        elif group == "compare":
            for run, names in [
                ("raw", ["accel", "slalom", "weave", "step", "trail", "hairpin"]),
                ("mirror", ["accel", "fast", "brake", "slalom", "practice"]),
            ]:
                tag = label + "_" + run
                metadata(lab, tag)
                for name in names:
                    if not (folder(tag) / (name + ".npz")).exists():
                        run_case(
                            tag,
                            name,
                            lab,
                            save_raw=True,
                            practice=name == "practice",
                            matching=run != "raw",
                            paired=run == "mirror",
                        )
            reset(lab)
        else:
            raise KeyError(group)
    print("Complete", label, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
