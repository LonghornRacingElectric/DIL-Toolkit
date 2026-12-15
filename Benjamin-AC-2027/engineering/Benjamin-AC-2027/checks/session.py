"""Local-only geometric and dynamical acceptance checks. Never part of the driver ZIP."""

from pathlib import Path
import ctypes as ct, win32gui, win32con, win32process, win32api, win32event
import subprocess as sp, os, shutil, sys, json, time, hashlib, uuid
import numpy as np
import mmap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from common import CAR, TRACK, ID, PAD, CFG, sha, ini, put, dump

GAME = Path(os.environ["BB_AC"])
LOG = Path(os.environ["BB_TMP"])
DOC = Path(os.environ.get("BB_DOC", str(Path.home() / "Documents/Assetto Corsa")))
SESSION = LOG / "running.json"
APP = GAME / "apps/lua/BenjaminBench27"
DEST = GAME / "content/cars" / ID
ROAD = GAME / "content/tracks" / PAD
APP_LUA = ROOT / "checks/BenjaminBench27.lua"


def sessions():
    active = []
    for pid in win32process.EnumProcesses():
        try:
            h = win32api.OpenProcess(0x1000, False, pid)
            text = ct.create_unicode_buffer(32768)
            n = ct.c_ulong(len(text))
            if ct.windll.kernel32.QueryFullProcessImageNameW(
                int(h), 0, text, ct.byref(n)
            ):
                name = Path(text.value).name.lower()
                if name in ("acs.exe", "acs_x86.exe", "assettocorsa.exe"):
                    active.append(pid)
            h.Close()
        except Exception:
            pass
    return active


def visible(pid):
    rows = []

    def cb(w, u):
        if win32process.GetWindowThreadProcessId(w)[1] == pid:
            rows.append(
                (
                    w,
                    win32gui.GetClassName(w),
                    win32gui.GetWindowText(w)[:90],
                    win32gui.GetWindowRect(w),
                    win32gui.IsWindowVisible(w),
                )
            )

    win32gui.EnumWindows(cb, None)
    return rows


def read():
    x = json.loads(SESSION.read_text())
    assert x["car"] == ID and Path(x["backup"]).resolve().parent == LOG.resolve()
    return x


class Lab:
    def __init__(self):
        self.pa = mmap.mmap(-1, 4194304, tagname="Local\\B27_Physics_41")
        self.app = mmap.mmap(-1, 256, tagname="Local\\B27_Session_41")
        self.p = np.frombuffer(self.pa, "<f4")
        self.a = np.frombuffer(self.app, "<f4")

    def status(self):
        print("CSP", self.a[:11].round(3), "car", self.p[:10].round(3))

    def latest(self):
        k = int(self.p[1])
        if k == 0:
            return None
        return self.p[256 : 256 + 4608 * 160].reshape(-1, 160)[(k - 1) % 4608].copy()


def stage(x):
    assert not sessions()
    if x.get("clean"):
        return
    for source, target in [(CAR, DEST), (TRACK, ROAD)]:
        target.mkdir(parents=True, exist_ok=False)
        shutil.copytree(source, target, dirs_exist_ok=True)
    if not x.get("driver"):
        p = DEST / "data/script.lua"
        put(
            p,
            p.read_text(encoding="utf8")
            + "\n"
            + (ROOT / "checks/capture.lua").read_text(),
        )
    APP.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(APP_LUA, APP / APP_LUA.name)
    ini(
        APP / "manifest.ini",
        {
            "ABOUT": dict(
                NAME="Benjamin Session Rig",
                AUTHOR="LHRe",
                VERSION="1.0",
                DESCRIPTION="Temporary local test only",
            ),
            "CORE": dict(LAZY="NONE", BACKGROUND="LUA"),
            "WINDOW_0": dict(
                ID="bench",
                NAME="Benjamin Lab",
                FUNCTION_MAIN="windowMain",
                SIZE=[120, 60],
            ),
        },
    )
    with (APP / APP_LUA.name).open("a") as f:
        f.write('\nfunction script.windowMain(dt) ui.text("B27 test") end\n')


def config():
    root = DOC / "cfg"
    track = os.environ.get("BB_TRACK", PAD)
    assert track in [PAD, "magione"] and (GAME / "content/tracks" / track).is_dir()
    if track != PAD:
        assert read()["driver"], (
            "Use a standard track only for uninstrumented smoke tests."
        )
    ini(
        root / "video.ini",
        {
            "VIDEO": dict(
                WIDTH=int(os.getenv("BB_WIDTH", "1152")),
                HEIGHT=int(os.getenv("BB_HEIGHT", "720")),
                FULLSCREEN=0,
                AASAMPLES=2,
                AAQUALITY=0,
                VSYNC=0,
                SHADOW_MAP_SIZE=1024,
                FPS_CAP_MS=16.6667,
                ANISOTROPIC=8,
                DISABLE_LEGACY_HDR=1,
            ),
            "CAMERA": dict(MODE="DEFAULT"),
            "POST_PROCESS": dict(
                ENABLED=int(os.getenv("BB_PP", "1")),
                FILTER="default",
                QUALITY=2,
                GLARE=1,
                DOF=0,
                RAYS_OF_GOD=0,
                FXAA=1,
            ),
            "REFRESH": dict(VALUE=60),
            "ASSETTOCORSA": dict(
                HIDE_ARMS=int(os.getenv("BB_HIDE_ARMS", "1")),
                HIDE_STEER=int(os.getenv("BB_HIDE_STEER", "0")),
                LOCK_STEER=0,
                WORLD_DETAIL=4,
            ),
            "CUBEMAP": dict(SIZE=256, FACES_PER_FRAME=0, FARPLANE=350),
            "SATURATION": dict(LEVEL=100),
            "EFFECTS": dict(FXAA=0, MOTION_BLUR=0, SMOKE=0, RENDER_SMOKE_IN_MIRROR=0),
            "MIRROR": dict(HQ=0, SIZE=256),
        },
    )
    ini(
        root / "controls.ini",
        {
            "HEADER": dict(INPUT_METHOD="KEYBOARD", VERSION=2),
            "STEER": dict(
                JOY=-1,
                AXLE=-1,
                LOCK=240,
                FF_GAIN=0,
                FILTER=0,
                GAMMA=1,
                SPEED_SENSITIVITY=0,
            ),
            "KEYBOARD": dict(
                GAS=38,
                BRAKE=40,
                LEFT=37,
                RIGHT=39,
                GEAR_UP=65,
                GEAR_DOWN=90,
                HANDBRAKE=32,
                STEERING_SPEED=1,
                STEERING_OPPOSITE_DIRECTION_SPEED=2,
                STEER_RESET_SPEED=2,
                MOUSE_STEER=0,
                MOUSE_ACCELERATOR_BRAKE=0,
            ),
            "SHIFTER": dict(ACTIVE=0),
            "FF_TWEAKS": dict(MIN_FF=0, CENTER_BOOST_GAIN=0),
        },
    )
    ini(
        root / "assists.ini",
        {
            "ASSISTS": dict(
                IDEAL_LINE=0,
                AUTO_BLIP=0,
                ABS=0,
                TRACTION_CONTROL=0,
                STABILITY_CONTROL=0,
                AUTO_SHIFTER=0,
                AUTO_CLUTCH=0,
                DAMAGE=0,
                FUEL_RATE=0,
                TYRE_WEAR=0,
                TYRE_BLANKETS=0,
                SLIPSTREAM=0,
                VISUALDAMAGE=0,
            )
        },
    )
    ini(
        root / "audio.ini",
        {
            "HEADER": dict(VERSION=2),
            "LEVELS": dict(
                MASTER=0,
                ENGINE=1,
                TYRES=1,
                WIND=1,
                OPPONENTS=0,
                DIRT_BOTTOM=1,
                UI=0,
                MUSIC=0,
            ),
            "SKIDS": dict(ENTRY_POINT=0.5),
        },
    )
    ini(root / "python.ini", {"SETTINGS": dict(ENABLE_PYTHON=0), "ACTIVE": dict()})
    ini(
        root / "race.ini",
        {
            "HEADER": dict(VERSION=2),
            "RACE": dict(
                MODEL=ID,
                MODEL_CONFIG="",
                SKIN="27_ember",
                TRACK=track,
                CONFIG_TRACK="",
                CARS=1,
                AI_LEVEL=95,
                FIXED_SETUP=0,
                DRIFT_MODE=0,
                STARTING_POSITION=1,
                PENALTIES=0,
                RACE_LAPS=1,
                JUMP_START_PENALTY=0,
                INI_VERSION=2,
            ),
            "CAR_0": dict(
                MODEL="-",
                SKIN="27_ember",
                DRIVER_NAME="Benjamin Test",
                NATIONALITY="USA",
                NATION_CODE="USA",
                SETUP="",
                BALLAST=0,
                RESTRICTOR=0,
                AI_LEVEL=95,
            ),
            "SESSION_0": dict(
                NAME="Practice", TYPE=1, DURATION_MINUTES=90, SPAWN_SET="PIT", LAPS=0
            ),
            "REMOTE": dict(ACTIVE=0),
            "GHOST_CAR": dict(RECORDING=0, PLAYING=0, SECONDS_ADVANTAGE=0),
            "REPLAY": dict(ACTIVE=0, FILENAME=""),
            "LIGHTING": dict(SUN_ANGLE=16, TIME_MULT=1, CLOUD_SPEED=0.1),
            "WEATHER": dict(NAME="3_clear"),
            "TEMPERATURE": dict(AMBIENT=20, ROAD=20),
            "DYNAMIC_TRACK": dict(
                SESSION_START=100, RANDOMNESS=0, SESSION_TRANSFER=100, LAP_GAIN=0
            ),
            "WIND": dict(SPEED_KMH_MIN=0, SPEED_KMH_MAX=0, DIRECTION_DEG=0),
            "LAP_INVALIDATOR": dict(ALLOWED_TYRES_OUT=-1),
            "GROOVE": dict(VIRTUAL_LAPS=1, MAX_LAPS=1, STARTING_LAPS=0),
            "BENCHMARK": dict(ACTIVE=0),
            "SPECIAL_EVENT": dict(ACTIVE=0, GUID=""),
            "OPTIONS": dict(USE_MPH=0, USE_FAHRENHEIT=0),
        },
    )


def backup(driver=False, clean=False):
    assert not SESSION.exists(), "Close the lab before starting again"
    assert not sessions(), sessions()
    assert (GAME / "acs.exe").exists() and (DOC / "cfg").exists()
    if not clean:
        assert not any(x.exists() for x in [DEST, ROAD, APP]), (
            "Car, pad or rig already present"
        )
    safe = LOG / (
        "session-" + time.strftime("%y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:5]
    )
    safe.mkdir(parents=True)
    opaque = [
        "cfg/" + s + ".ini"
        for s in [
            "race",
            "video",
            "controls",
            "assists",
            "audio",
            "python",
            "camera_onboard",
            "camera_manager",
            "acos",
            "user_ff",
            "telemetry_user",
            "exposure",
            "extension/state/odometers",
            "extension/state/lua/wfx_impl/base",
            "gameplay",
            "system",
            "race_out",
            "assetto_corsa",
            "apps",
            "extension/gui",
            "extension/general",
            "extension/new_behaviour",
        ]
    ]
    opaque += [
        "logs/log.txt",
        "logs/custom_shaders_patch.log",
        "logs/py_log.txt",
        "logs/errors.txt",
        "out/race_out.json",
        "out/laps.ini",
        "out/warnings.json",
    ]
    saved = {}
    for name in opaque:
        path = DOC / name
        if path.exists():
            q = safe / name
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, q)
            assert sha(q) == sha(path)
            saved[name] = sha(q)
        else:
            saved[name] = None
    x = dict(car=ID, driver=driver, clean=clean, backup=str(safe), saved=saved, pid=0)
    dump(SESSION, x)
    return x


def launch():
    x = read()
    assert not sessions()
    for n in [
        "logs/log.txt",
        "logs/custom_shaders_patch.log",
        "logs/py_log.txt",
        "logs/errors.txt",
    ]:
        path = DOC / n
        if path.exists() and not x.get("launched", False):
            assert x["saved"][n] == sha(path)
            path.write_bytes(b"")
    si = sp.STARTUPINFO()
    si.dwFlags |= sp.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    p = sp.Popen(
        [str(GAME / "acs.exe")],
        cwd=GAME,
        startupinfo=si,
        stdin=sp.DEVNULL,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,
    )
    x["pid"] = p.pid
    x["launched"] = True
    x["at"] = time.time()
    dump(SESSION, x)
    print("Started own session", p.pid)


def start():
    x = backup("--driver" in sys.argv)
    stage(x)
    config()
    launch()


def status():
    x = read()
    print(
        "pid",
        x["pid"],
        "active",
        sessions(),
        "elapsed",
        round(time.time() - x.get("at", time.time()), 1),
    )
    print(visible(x["pid"])[:7])
    lab = Lab()
    lab.status()
    w = lab.latest()
    if w is not None:
        print(w[:40].round(4), w[40:].reshape(4, 30)[:, :12].round(3))


def shutdown():
    x = read()
    pid = x["pid"]
    if pid and pid in sessions():
        h = win32api.OpenProcess(0x101001, False, pid)
        buf = ct.create_unicode_buffer(32768)
        n = ct.c_ulong(len(buf))
        assert ct.windll.kernel32.QueryFullProcessImageNameW(
            int(h), 0, buf, ct.byref(n)
        )
        assert Path(buf.value).resolve() == (GAME / "acs.exe").resolve()
        for hwnd, cl, title, rect, vis in visible(pid):
            if "Assetto Corsa" in title or cl == "KUNOS" or cl == "#32770":
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        if win32event.WaitForSingleObject(h, 2800) == win32con.WAIT_TIMEOUT:
            win32api.TerminateProcess(h, 0)
            win32event.WaitForSingleObject(h, 5000)
        h.Close()
    assert not sessions(), sessions()


def restore():
    x = read()
    shutdown()
    safe = Path(x["backup"])
    assert safe.parent.resolve() == LOG.resolve() and safe.name.startswith("session-")
    for rel, expect in x["saved"].items():
        p = DOC / rel
        assert DOC.resolve() in p.resolve().parents
        if expect:
            assert sha(safe / rel) == expect
            if not p.exists() or sha(p) != expect:
                shutil.copy2(safe / rel, p)
            assert sha(p) == expect
        elif p.exists():
            p.rename(safe / ("created_" + rel.replace("/", "_")))
    if not x["clean"]:
        for q in [DEST, ROAD, APP]:
            if q.exists():
                assert q.resolve().parent in [
                    (GAME / a).resolve()
                    for a in ("content/cars", "content/tracks", "apps/lua")
                ]
                assert not q.is_symlink() and not q.is_junction()
                assert q.name in [ID, PAD, "BenjaminBench27"]
                shutil.move(str(q), str(safe / q.name))
    dump(safe / "restored.json", x)
    SESSION.unlink()
    print(
        "Restored test settings and verified",
        len(x["saved"]),
        "initial files. Temporary builds removed.",
    )


if __name__ == "__main__":
    fn = sys.argv[1]
    assert fn in ("start", "status", "shutdown", "restore", "launch")
    globals()[fn]()
