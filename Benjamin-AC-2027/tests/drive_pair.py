"""Optional maintainer test on an idle Windows AC rig. Never shipped to the player."""
import argparse
import configparser
import gc
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import time

import numpy as np


def require(flag, message):
    if not flag:
        raise RuntimeError(message)


def run(s, folder, manifest, mode, swapped=False, overlap=False):
    car_id = "lhre_benjamin27_r20" + ("_off" if (mode == "OFF") != swapped else "")
    s.ID = car_id
    s.DEST = s.GAME / "content/cars" / s.ID
    require(not s.sessions() and not s.APP.exists(), "AC or bench in use")
    require(s.DEST.resolve().parent == (s.GAME / "content/cars").resolve(), "Invalid car path")
    require(s.APP.resolve().parent == (s.GAME / "apps/lua").resolve(), "Invalid bench path")
    for name, digest in manifest.items():
        require(s.sha(s.GAME / name) == digest, name)
    folder.mkdir(exist_ok=False)
    before = s.backup(driver=True, clean=True)
    safe = Path(before["backup"])
    lab = None
    made_app = False
    samples = []
    try:
        s.APP.mkdir(exist_ok=False)
        made_app = True
        rig = s.APP_LUA.read_text(encoding="utf-8").replace("lhre_benjamin27_r20", car_id)
        # Observe the force, body torque and heartbeat without editing the player car.
        rig = rig.replace("p[53]=c.steerTorque or 0", """p[53]=c.steerTorque or 0
    p[63]=ph.scriptControllerInputs[26]
    p[38]=ph.scriptControllerInputs[29]
    p[39]=ph.scriptControllerInputs[31]""")
        s.put(s.APP / s.APP_LUA.name, rig)
        s.ini(s.APP / "manifest.ini", {"ABOUT": dict(NAME="2027 temporary QA", AUTHOR="LHRe", VERSION="1.0"),
                                      "CORE": dict(LAZY="NONE", BACKGROUND="LUA")})
        s.config()
        # Complete the isolated keyboard profile. Keep normal user bindings untouched.
        controls = s.DOC / "cfg/controls.ini"
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.optionxform = str
        cfg.read(controls)
        cfg["KEYBOARD"].update(STEER_GAIN="1", LOOKAHEAD_POINTS="6", MOUSE_SPEED="0.1")
        keys = ("GEARUP GEARDN HANDBRAKE KERS DRS GLANCELEFT GLANCERIGHT GLANCEBACK ACTION_HEADLIGHTS "
                "ACTION_HEADLIGHTS_FLASH ACTION_HORN BALANCEUP BALANCEDN ACTION_CHANGE_CAMERA ABSUP ABSDN "
                "TCUP TCDN TURBOUP TURBODN ENGINE_BRAKE_UP ENGINE_BRAKE_DN MGUK_DELIVERY_UP "
                "MGUK_DELIVERY_DN MGUK_RECOVERY_UP MGUK_RECOVERY_DN MGUH_MODE")
        for key in keys.split():
            cfg[key] = {"KEY": {"GEARUP": "65", "GEARDN": "90"}.get(key, "-1")}
        s.ini(controls, {k: dict(cfg[k]) for k in cfg.sections()})
        config = s.DOC / "cfg/race.ini"
        s.put(config, config.read_text().replace("[CAR_0]\n", "[CAR_0]\nMODEL_CONFIG=\n"))
        for file, value in [("race", "ACTIVE=0"), ("audio", "MASTER=0"), ("controls", "FF_GAIN=0")]:
            require(value in (s.DOC / "cfg" / (file + ".ini")).read_text(), "Unsafe test settings")
        race = (s.DOC / "cfg/race.ini").read_text()
        require("[REMOTE]\nACTIVE=0" in race and f"MODEL={car_id}\n" in race, "Incorrect practice car")
        s.launch()
        lab = s.Lab()
        p = lab.a
        limit = time.monotonic() + 75
        while not (p[0] == 2741 and p[4] > 0 and p[2] == 0 and p[1] > 100 and p[3] == 0):
            require(time.monotonic() < limit and s.read()["pid"] in s.sessions(), "Startup failed")
            time.sleep(.08)
        require(p[63] == 27 and p[52] == int(mode == "ON"), "Incorrect mode or missing physics")
        require(p[50] == 0 and p[62] == 0, "Check saved pedal and mounting settings")
        p[11] = 0
        p[10] = 3
        time.sleep(.65)
        p[12], p[13], p[10] = 1, 0, 6
        snap = s.APP / "frame_1.png"
        limit = time.monotonic() + 10
        while not (p[13] == 1 and snap.is_file() and snap.stat().st_size):
            require(time.monotonic() < limit and p[13] != -1, "Cockpit capture failed")
            time.sleep(.05)
        shutil.copyfile(snap, folder / "cockpit.png")
        p[31:36] = 0
        p[30] = 1
        time.sleep(.3)
        require(p[37] == 1, "Driver input unavailable")
        p[34] = 1
        time.sleep(.31)
        require(p[42] == 1, "Could not select D")
        t0, clock = time.monotonic(), float(p[5])
        while True:
            t = (float(p[5]) - clock) * .001
            require(time.monotonic() < t0 + 22 and s.read()["pid"] in s.sessions(), "Session stalled")
            if overlap:
                p[32] = 1.0 if t < 2.7 else max(0, min(.22, (t-3.2) * .57))
                p[31] = 1.0 if t < 1.25 else 0
            else:
                p[31] = max(0, min(.47, t * .65, (2.35-t) * 1.2))
                p[33] = .16 * math.sin(math.pi * (t-1.15)) if 1.15 < t < 3.15 else 0
                p[32] = max(0, min(.22, (t-3.2) * .57))
            if not samples or p[5] != samples[-1][0]:
                samples.append(p[[5, 40, 41, 42, 43, 44, 45, 49, 50, 51, 52, 62, 63, 38, 39]].astype(float))
            if (t > 4 and p[40] < .3) or t > 8:
                break
            time.sleep(.008)
        p[31:36] = 0
        p[30] = 0
    finally:
        if lab is not None and lab.a[0] == 2741:
            lab.a[31:36] = 0
            lab.a[30] = 0
            lab.a[10] = 5
            end = time.monotonic() + 9
            while time.monotonic() < end and s.read()["pid"] in s.sessions():
                time.sleep(.15)
        s.shutdown()
        require(not s.sessions(), "Session is still open")
        for name in ("log.txt", "custom_shaders_patch.log", "errors.txt"):
            log = s.DOC / "logs" / name
            if log.exists():
                shutil.copyfile(log, folder / name)
        if made_app and s.APP.exists():
            require(not s.APP.is_symlink() and not s.APP.is_junction() and s.APP.name == "BenjaminBench27",
                    "Unexpected test app path")
            s.APP.rename(safe / "rig")
        s.restore()
    for name, digest in manifest.items():
        require(s.sha(s.GAME / name) == digest, name)
    data = np.asarray(samples)
    np.savetxt(folder / "drive.csv", data, fmt="%.9g", delimiter=",", comments="",
               header="sim_ms,kmh,rpm,gear,gas,brake,steer_deg,motor_Nm,practice,steer_in,match,pair,live,frame_N,torque_Nm")
    log = (folder / "custom_shaders_patch.log").read_text(encoding="utf8", errors="replace")
    base = (folder / "log.txt").read_text(encoding="utf8", errors="replace")
    require(not (folder / "errors.txt").stat().st_size and "lua error" not in log.lower()
            and "lua script error" not in log.lower(), "AC/CSP errors")
    require("content/cars/" + car_id + "/data/" in base, "Incorrect car")
    require("R20 Hybrid 12 psi" in log and "Benjamin27 Orion running 7" in log, "R20/audio not loaded")
    require(f"Benjamin27 physics {car_id} correlation {mode}" in log, "Wrong live mode")
    require(np.all(data[:, 10] == int(mode == "ON")) and np.all(data[:, 12] == 27), "Mode changed")
    require(np.all(data[:, 8] == 0) and np.all(data[:, 11] == 0), "Unexpected driver options")
    if overlap:
        require("2027 pedal overlap" in log and np.any((data[:, 4] > .95) & (data[:, 5] > .95)),
                "Missing pedal overlap warning")
        require(data[:, 1].max() < 3 and data[:, 2].max() > 3000, "Unexpected overlap response")
        coast = data[(data[:, 4] < .01) & (data[:, 5] > .95), 2]
        stopped = np.flatnonzero(coast < 50)
        require(len(stopped) and coast[stopped[0]:].max() < 150, "Shaft rebound under braking")
    else:
        require("2027 pedal overlap" not in log, "False overlap warning")
        require(data[:, 1].max() > 30 and data[:, 4].max() > .45 and data[:, 5].max() > .2 and
                abs(data[:, 6]).max() > 10 and data[-1, 1] < .4, "Driver test failed")
        require(bool(data[:, 13].max() > 0) == (mode == "ON") and bool(data[:, 14].max() > 0) == (mode == "ON"),
                "Correction signals disagree with requested mode")
    require(not s.APP.exists(), "Temporary rig remains installed")
    result = dict(car=car_id, mode=mode, tire="R20 Hybrid 12 psi", audio_samples=7,
                  observations=len(data), max_speed_kmh=round(data[:, 1].max(), 3),
                  peak_steer_deg=round(abs(data[:, 6]).max(), 3), final_speed_kmh=round(data[-1, 1], 3),
                  peak_frame_N=round(data[:, 13].max(), 4), peak_tensor_Nm=round(data[:, 14].max(), 4),
                  mode_constant=True, restored_profile_entries=len(before["saved"]),
                  player_files_verified=len(manifest), rig_removed=True, drive_sha256=s.sha(folder / "drive.csv"),
                  cockpit_sha256=s.sha(folder / "cockpit.png"))
    s.dump(folder / "result.json", result)
    print(result, flush=True)


def main():
    if not __debug__ or sys.platform != "win32":
        raise SystemExit("Run on Windows, with Python assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--scratch", required=True, type=Path)
    parser.add_argument("--mode", choices=("ON", "OFF", "both"), default="both")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] /
                        "engineering/Benjamin-AC-2027")
    parser.add_argument("--swapped", action="store_true", help="Verify the -SwapCarSlots installation")
    parser.add_argument("--overlap", action="store_true", help="Hold both pedals, then lift with brakes held")
    args = parser.parse_args()
    args.scratch = args.scratch.resolve()
    args.scratch.mkdir(parents=True, exist_ok=True)
    os.environ.update(BB_TMP=str(args.scratch), BB_TRACK="lhre_benjamin27_lab", BB_WIDTH="1920", BB_HEIGHT="1080")
    sys.path.insert(0, str(args.source / "checks"))
    import session as s
    manifest = json.loads(args.manifest.read_text())["files"]
    require(len(manifest) == 119 and not s.SESSION.exists(), "Check the release manifest and scratch directory")
    if args.swapped:
        for suffix in ("data/script.lua", "data/car.ini", "ui/ui_car.json"):
            a, b = ["content/cars/lhre_benjamin27_r20" + slot + "/" + suffix for slot in ("", "_off")]
            manifest[a], manifest[b] = manifest[b], manifest[a]
    for mode in (("ON", "OFF") if args.mode == "both" else [args.mode]):
        run(s, args.scratch / mode, manifest, mode, args.swapped, args.overlap)
        gc.collect()


if __name__ == "__main__":
    main()
