"""Exercise the unmodified car through standard AC controls in the isolated session.
No changes to system audio, no keyboard events, no physical wheel output.
"""

from session import *
from photos import photo
from common import RESULT
import configparser


def actual():
    rec = read()
    assert rec["pid"] in sessions() and rec["driver"] and not rec["clean"]
    race = configparser.RawConfigParser()
    race.read(DOC / "cfg/race.ini")
    assert race.get("RACE", "MODEL") == ID and race.getint("REMOTE", "ACTIVE") == 0
    track = race.get("RACE", "TRACK")
    assert track in (PAD, "magione")
    assert sha(CAR / "data/script.lua") == sha(DEST / "data/script.lua")
    assert sha(CAR / "extension/dashboard.lua") == sha(DEST / "extension/dashboard.lua")
    lab = Lab()
    a = lab.a
    deadline = time.monotonic() + 19
    while not (a[0] == 2741 and a[4] > 0 and a[2] == 0 and a[1] > 100):
        if time.monotonic() > deadline:
            raise TimeoutError(a[:11])
        time.sleep(0.06)
    assert lab.p[0] == 0
    return lab, track


def verify(folder, images=False):
    l, track = actual()
    a = l.a
    res = dict(
        car=ID,
        track=track,
        script_sha256=sha(DEST / "data/script.lua"),
        dash_sha256=sha(DEST / "extension/dashboard.lua"),
        hardware="Disabled. Local driver commands through CSP overrideCarControls, keyboard profile. Test session muted.",
        instrumented_car=False,
        samples=[],
    )

    def check_point(label):
        p = a.copy()
        assert np.isfinite(p).all() and p[0] == 2741 and not p[2] and not p[3]
        row = {"step": label, "session_s": float(p[5]) / 1000}
        keys = [
            "speed_kph",
            "rpm",
            "gear",
            "gas",
            "brake",
            "steer_deg",
            "X_m",
            "Z_m",
            "internal_rpm",
            "shaft_Nm",
            "practice",
            "hand_input",
            "correlation",
            "steering_signal",
            "fl_kappa",
            "fr_kappa",
            "rl_kappa",
            "rr_kappa",
            "fl_spin",
            "fr_spin",
            "rl_spin",
            "rr_spin",
            "mirrored",
        ]
        for key, x in zip(keys, p[40:63]):
            row[key] = float(x)
        res["samples"].append(row)
        print(
            label, np.round(p[[40, 41, 42, 43, 44, 45, 49, 50, 52, 62]], 3), flush=True
        )
        return p

    def shift(direction, gear):
        a[34] = direction
        time.sleep(0.35)
        assert a[42] == gear, (a[42], gear)

    def menu(desired):
        a[31:36] = 0
        a[21] = 1
        a[10] = 2
        time.sleep(1.2)
        assert a[2] == 1
        a[22:25] = desired
        a[25:28] = 0
        a[28] = 1
        a[10] = 12
        time.sleep(0.37)
        assert np.all(a[25:28] == 1)
        a[10] = 11
        time.sleep(0.2)
        a[21] = 0
        time.sleep(1.35)
        assert np.all(a[[50, 52, 62]] == desired)
        assert a[2] == 0

    def stop(gain=0.235):
        a[31:34] = [0, gain, 0]
        start = time.monotonic()
        time.sleep(0.24)
        check_point("brake")
        while a[40] > 0.10:
            if time.monotonic() - start > 8.0:
                raise TimeoutError(a[40:])
            time.sleep(0.05)
        time.sleep(1.35)
        p = check_point("halt")
        assert p[40] < 0.1, p
        a[32] = 0

    def run():
        a[31:36] = 0
        a[30] = 1
        time.sleep(0.25)
        assert a[37] == 1
        pre = check_point("default")
        assert np.all(pre[[42, 50, 52, 62]] == [0, 0, 1, 0])
        shift(1, 1)
        check_point("engaged")
        if track != "magione":
            for i in range(28):
                a[31] = min(0.53, 0.53 * (i + 1) / 11)
                time.sleep(0.089)
            p = check_point("accelerate")
            assert 32 < p[40] < 74 and p[41] > 1250 and p[49] > 102
            if images:
                photo(int(images), -1, 0.18)
            a[31] = 0.042
            a[33] = 0.095
            time.sleep(0.33)
            p = check_point("turn")
            assert abs(p[45] - 11.4) < 0.2 and abs(p[53]) > 0.4
            if images:
                photo(int(images) + 1, -1, 0.1)
            a[33] = 0
            time.sleep(0.26)
            a[32] = 0.228
            a[31] = 0
            stop()
            shift(-1, 0)
            check_point("neutral")
            shift(-1, -1)
            a[31] = 0.2
            time.sleep(1.1)
            p = check_point("reverse")
            assert p[49] < -28 and p[60] < -5 and p[61] < -5 and p[40] > 4
            stop(0.18)
            shift(1, 0)
            menu([1, 0, 1])
            check_point("changed_controls")
            shift(1, 1)
            a[31] = 1
            time.sleep(1.7)
            p = check_point("practice_from_full_pedal")
            assert (
                p[40] > 30
                and 132 < p[49] < 150
                and p[43] > 0.995
                and max(abs(p[56:58])) < 0.15
            )
            if images:
                photo(int(images) + 2, -1, 0.08)
            stop(0.78)
            menu([0, 1, 0])
            check_point("back_to_defaults")
        else:
            # A short roll at the standard circuit. No asset extraction.
            a[31] = 0.335
            time.sleep(2.45)
            p = check_point("pit_drive")
            assert p[40] > 18 and p[41] > 750 and p[49] > 50
            stop()

    try:
        run()
    finally:
        a[21] = 0
        a[31:36] = 0
        a[30] = 0
    path = DOC / "logs/custom_shaders_patch.log"
    log = path.read_text(encoding="utf8", errors="replace")
    res["audio_events"] = [
        s[s.index("Benjamin27 audio") :].strip()
        for s in log.splitlines()
        if "Benjamin27 audio" in s
    ][-5:]
    for name in ["rotor", "stator", "reduction", "fan"]:
        assert "Benjamin27 audio " + name + " valid=true" in log
    assert "Benjamin27 audio turning true rpm " in log, res["audio_events"]
    res["spinners"] = [
        s[s.index("B27 spinner") :].strip()
        for s in log.splitlines()
        if "B27 spinner CUSTOM" in s
    ][-6:]
    if track == PAD:
        assert len(res["spinners"]) == 6
    filename = "driver_check.json" if track == PAD else "circuit_check.json"
    dump(folder / filename, res)
    print("OK", track, len(res["samples"]), filename, flush=True)


if __name__ == "__main__":
    verify(RESULT, int(sys.argv[1]) if len(sys.argv) > 1 else False)
