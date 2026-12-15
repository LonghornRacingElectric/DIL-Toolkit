"""Run only the 2027 instrumented copy in a temporary, offline AC session.
No changes to installed car/pad. Private config backup never goes into the study.
"""

from pathlib import Path
import os, sys, shutil, json
import numpy as np

HERE = Path(__file__).resolve().parent
WK = Path(os.environ.get("BB_WK", HERE.parents[1] / "Benjamin-AC-2027"))
sys.path[:0] = [str(WK / "checks"), str(WK / "tools")]
import session as s
from common import sha, dump, put
import dynamic, holds
from run import ready, run, series
from drive import reset

ORIG = s.ID, s.PAD
s.ID, s.PAD = "lhre_b27_test_balance", "lhre_b27_test_pad"
s.DEST = s.GAME / "content/cars" / s.ID
s.ROAD = s.GAME / "content/tracks" / s.PAD
s.APP_LUA = s.LOG / "BenjaminBench27.lua"
OUT = HERE / "ac"
OUT.mkdir(exist_ok=True)
SLOTS = (s.DEST, s.ROAD, s.APP)
PROOF = json.loads((WK / "results/runs/final/manifest.json").read_text())
assert __debug__ and s.LOG.resolve() != HERE.resolve()
assert s.LOG.resolve() not in [s.DOC.resolve(), s.GAME.resolve()]
os.environ.update(BB_WIDTH="800", BB_HEIGHT="600", BB_PP="0", BB_TRACK=s.PAD)


def extra(x):
    path = Path(x["backup"])
    # Include any rotating archives, replay temp and telemetry files the game could update.
    for section in ("cfg", "logs", "out", "replay/temp"):
        for f in sorted((s.DOC / section).rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(s.DOC).as_posix()
            if rel not in x["saved"]:
                assert f.resolve() == f.absolute() and path.resolve() in (path / rel).resolve().parents
                dst = path / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
                x["saved"][rel] = sha(dst)
                assert sha(f) == x["saved"][rel]
    dump(s.SESSION, x)


def check():
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
        raise RuntimeError("Enable assertions")
    assert not s.sessions() and not s.SESSION.exists()
    assert all(not f.exists() and f.resolve() == f for f in SLOTS)
    assert not (s.DOC / "setups" / s.ID).exists()
    assert sha(s.GAME / "acs.exe") == PROOF["engine"] and sha(s.GAME / "dwrite.dll") == PROOF["patch"]
    for name, expect in json.loads((WK / "out/manifest.json").read_text()).items():
        assert sha(s.GAME / name) == expect == sha(WK / "out/assettocorsa" / name)
    for file, sig in PROOF["sources"].items():
        assert sha(WK / file) == sig
    print("Release and game hashes match. Test paths clear.", flush=True)


def start():
    check()
    s.LOG.mkdir(exist_ok=True, parents=True)
    txt = (WK / "checks/BenjaminBench27.lua").read_text(encoding="utf8")
    for old, new in zip(ORIG, (s.ID, s.PAD)):
        txt = txt.replace(old, new)
    put(s.APP_LUA, txt)
    x = s.backup()
    extra(x)
    s.stage(x)
    for key, dest, new in zip(ORIG, SLOTS, (s.ID, s.PAD)):
        (dest / (key + ".kn5")).rename(dest / (new + ".kn5"))
    lod = s.DEST / "data/lods.ini"
    put(lod, lod.read_text().replace(ORIG[0], s.ID))
    assert sha(s.DEST / "data/script.lua") == PROOF["lab_script"]
    assert sha(s.CAR / "data/script.lua") == PROOF["driver_script"]
    assert all(
        sha(s.DEST / "data" / name) == digest
        for name, digest in PROOF["vehicle_files"].items()
        if name not in ("lods.ini", "script.lua")
    )
    s.config()
    s.launch()
    lab = ready(45)
    assert abs(lab.p[2] - 0.003) < 1e-7
    settings = {
        **PROOF,
        "app_id": s.ID,
        "track_id": s.PAD,
        "procedure": "Rolling entry, then constant-speed holds or prescribed open-loop inputs. Each run starts after a full reset. See experiment.py.",
        "unmodified_car": ORIG[0],
        "unmodified_track": ORIG[1],
        "app_variant": sha(s.APP / s.APP_LUA.name),
        "test_lod": sha(lod),
        "driver_car_lod": sha(s.CAR / "data/lods.ini"),
    }
    manifest = OUT / "manifest.json"
    if manifest.exists():
        assert json.loads(manifest.read_text()) == settings
    dump(manifest, settings)
    print("AC ready, tick", lab.p[2], flush=True)
    return lab


def finish():
    x = s.read()
    safe = Path(x["backup"])
    assert safe.resolve().parent == s.LOG.resolve()
    s.restore()
    assert all(not f.exists() for f in SLOTS)
    for name, expected in x["saved"].items():
        assert (sha(s.DOC / name) if (s.DOC / name).is_file() else None) == expected
    # Preserve only our generated session artifacts outside the active profile.
    for path in [s.DOC / "setups" / s.ID, *(s.DOC / "replay/temp").glob("*" + s.ID + "*")]:
        if (
            path.exists()
            and s.ID in path.name
            and path.resolve() == path
            and path.parent in [s.DOC / "setups", s.DOC / "replay/temp"]
        ):
            if path.relative_to(s.DOC).as_posix() not in x["saved"]:
                dest = safe / ("session-" + path.name)
                assert not dest.exists() and dest.resolve().parent == safe.resolve()
                path.rename(dest)
    check()
    print("Recovered", len(x["saved"]), "profile and log paths, removed lab builds.", flush=True)


def write_npz(path, **kwargs):
    assert path.parent.resolve() == OUT.resolve() and not path.exists()
    tmp = path.with_suffix(".part")
    with tmp.open("xb") as f:
        np.savez_compressed(f, **kwargs)
    tmp.rename(path)


def hold(lab, name, v, h, mode=1, mirror=0, extra=False):
    p = OUT / (name + ".npz")
    delay = max(3.06, 1.54 + v / 6.45)
    period = 4.20 if extra else (2.72 if v == 22 else 2.98)
    if p.exists():
        with np.load(p) as z:
            assert (
                z["v"] == v
                and np.array_equal(z["hand"], h)
                and z["mode"] == mode
                and z["mirror"] == mirror
                and z["period"] == period
            )
        return
    reset(lab)
    seq = series((delay + len(h) * period, 0, 0, 0))
    assert len(seq) <= 4450
    lab.p[35] = 1 - mode
    lab.p[36] = mirror
    x = run(None, seq, lab, 3, [v, *(h + [h[-1]] * (3 - len(h))), delay, period, 0.96, 0, 1])
    assert (
        np.isfinite(x).all()
        and np.all(x[-100:, 38] == mode)
        and np.all(x[-100:, 39] == 0)
        and np.all(x[-100:, 14] == mirror)
    )
    tab = holds.extract(x, v, h, delay, period)
    write_npz(p, x=x, v=v, hand=h, delay=delay, period=period, mode=mode, mirror=mirror)
    print(
        "AC",
        name,
        h,
        "g",
        [round(q["lat_g"], 4) for q in tab],
        "scatter",
        round(max(q["lat_g_sd"] for q in tab), 4),
        "dv",
        round(max(abs(q["speed_mps"] - v) for q in tab), 4),
        flush=True,
    )


def transient(lab, name, case, mode=1, mirror=0):
    from experiment import plan, input_at

    speed, duration = plan(case)
    p = OUT / (name + ".npz")
    pre = round((2.55 + speed / 6.65) / 0.003)
    cmd = np.zeros((pre + round(duration / 0.003) + 5, 5))
    cmd[:, 3:] = [1, 2]
    for j in range(len(cmd) - pre):
        g, b, h = input_at(case, j * 0.003)
        cmd[pre + j, :3] = [g, b, -h / 120.0]
    if p.exists():
        with np.load(p) as z:
            assert (
                z["case"] == case
                and z["mode"] == mode
                and z["mirror"] == mirror
                and np.array_equal(z["cmd"], cmd)
            )
        return
    reset(lab)
    lab.p[35] = 1 - mode
    lab.p[36] = mirror
    x = run(None, cmd, lab, 4, [speed, 0, 0, 0, 0.003 * pre, 1, 1, 0, 1], brake=0.31)
    t = dynamic.table(x, pre)
    assert (
        np.all(np.isfinite(x))
        and np.all(t.correlation == mode)
        and np.all(t.practice == 0)
        and np.all(x[pre:, 14] == mirror)
    )
    assert abs(t.speed_mps.iloc[0] - speed) < 0.05
    assert np.max(abs(cmd[pre:, :3] - x[pre:, 4:7])) < 1e-6
    write_npz(p, x=x, cmd=cmd, pre=pre, case=case, mode=mode, mirror=mirror)
    print(
        "AC",
        name,
        "peak r",
        round(np.degrees(abs(t.yaw_rps).max()), 3),
        "peak beta",
        round(abs(t.beta_deg).max(), 3),
        "peak g",
        round(abs(t.lat_g).max(), 4),
        flush=True,
    )


def execute(tasks):
    assert not s.SESSION.exists()
    try:
        lab = start()
        for op, params in tasks:
            (hold if op == "hold" else transient)(lab, *params)
        reset(lab)
    finally:
        if s.SESSION.exists():
            finish()


if __name__ == "__main__":
    if sys.argv[1] == "restore":
        finish()
    elif sys.argv[1] == "check":
        check()
    else:
        from experiment import jobs

        tasks = jobs(sys.argv[1:])
        assert tasks
        print(len(tasks), "trials", flush=True)
        execute(tasks)
