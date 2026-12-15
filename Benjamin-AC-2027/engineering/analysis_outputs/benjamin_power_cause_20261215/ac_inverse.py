"""Temporary AC test modes for reciprocal wheel-load intervention. Uses the original session guards."""

from pathlib import Path
import os, json, sys, hashlib
import numpy as np
import pandas as pd
from cases import CENTRAL, CHECKS, MODES

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "benjamin_balance_20261215"
WORK = ROOT.parents[1]
os.environ["BB_WK"] = str(WORK / "Benjamin-AC-2027")
os.environ["BB_TMP"] = str(WORK / "tmp" / "benjamin-power-cause-20261215")
os.environ.setdefault("BB_AC", r"C:\Program Files (x86)\Steam\steamapps\common\assettocorsa")
sys.path.insert(0, str(BASE))
import ac_lab as lab
from ac_lab import s, sha, put, dump
from samples import derive
from experiment import plan


def sig(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


saved = {
    rel: digest
    for digest, rel in (r.split("  ", 1) for r in (BASE / "SHA256SUMS.txt").read_text().splitlines())
}
assert all(
    sig(BASE / key) == saved[key]
    for key in ["ac_lab.py", "experiment.py", "samples.py", "provenance.json", "raw.sha256"]
)
origins = {
    rel: digest
    for digest, rel in (r.split("  ", 1) for r in (BASE / "raw.sha256").read_text().splitlines())
}
lab.OUT = ROOT / "ac"
lab.OUT.mkdir(exist_ok=True)


def swap(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b)


def edit_controller(t):
    t = swap(
        t,
        "local function prepare(i,dt,h)",
        r"""
local diagMode,diagTick,diagNormal,diagInput=0,-1,0,nil
local function prepare(i,dt,h)""",
    )
    # Use the native load to invert the AC tire torque. Only MF/relaxation receive the prescribed signal.
    t = swap(
        t,
        "  e.load=f; e.w=w.angularSpeed",
        r"""  local measured=f
  if diagInput and (diagMode==8 or (diagMode==9 and i>=2) or (diagMode==10 and i<2)) then
    local k=min(579.9999999,diagTick*.5)
    local j=math.floor(k)
    local off=62000+4*j+i
    f=diagInput[off]+(k-j)*(diagInput[off+4]-diagInput[off])
  end
  e.load=f; e.w=w.angularSpeed""",
    )
    t = swap(
        t, "e.rl=R-min(.025,f/road.VERTICAL_STIFFNESS)", "e.rl=R-min(.025,measured/road.VERTICAL_STIFFNESS)"
    )
    t = swap(t, "  p[ix+7]=W.clutch", "  p[ix+7]=diagNormal")
    t = swap(t, "p[ix+9]=W.rpm", "p[ix+9]=diagMode")
    t = swap(t, "p[ix+n+1]=w.slipAngle", "p[ix+n+1]=wheels[i].load")
    head = "function script.update(dt)\n  run(dt)\n  driverOriginal(dt)"
    return swap(
        t,
        head,
        (ROOT / "inverse.lua").read_text(encoding="utf8")
        + "\n"
        + head.replace("  driverOriginal(dt)", "  diagTest(dt)\n  driverOriginal(dt)"),
    )


def edit_app(t):
    return swap(
        t,
        "    dst[40]=dst[19]",
        r"""    if dst[22]>=8 then
      for i=0,2323 do src[62000+i]=dst[822000+i] end
    end
    dst[40]=dst[19]""",
    )


original_launch = s.launch


def launch():
    # Write only into the two new and checked private slots created by this session.
    assert s.read()["car"] == s.ID and s.ID.startswith("lhre_b27_test_")
    ctrl = s.DEST / "data/script.lua"
    app = s.APP / s.APP_LUA.name
    assert s.DEST != s.CAR and ctrl.resolve() == ctrl and app.resolve() == app
    assert (
        sha(ctrl) == lab.PROOF["lab_script"]
        and app.read_bytes()
        == s.APP_LUA.read_bytes() + b'\r\nfunction script.windowMain(dt) ui.text("B27 test") end\r\n'
    )
    put(ctrl, edit_controller(ctrl.read_text(encoding="utf8")))
    put(app, edit_app(app.read_text(encoding="utf8")))
    h = {
        "original_lab_sha256": lab.PROOF["lab_script"],
        "controller_sha256": sha(ctrl),
        "app_sha256": sha(app),
        "force_control": MODES,
        "note": "Only the lab copy uses these diagnostics. Index 7 is heave force in N, 9 is mode and corner channel 1 is effective tire input load.",
    }
    p = lab.OUT / "diagnostic.json"
    if p.exists():
        assert json.loads(p.read_text()) == h
    else:
        dump(p, h)
    original_launch()


s.launch = launch


def loads(key):
    f = BASE / "bob/maneuvers" / (key + "_transient_fine.csv")
    assert sig(f) == origins[f.relative_to(BASE).as_posix()]
    df = pd.read_csv(f)
    assert plan(key)[1] == 3.48 and np.allclose(df.time_s, np.arange(len(df)) * 0.006)
    z = df[["FL_Fz_N", "FR_Fz_N", "RL_Fz_N", "RR_Fz_N"]].values
    assert len(z) <= 581 and np.min(z) >= 0 and np.max(z) < 1800
    return np.pad(z, [(0, 581 - len(z)), (0, 0)], mode="edge")


def get(key, mode):
    with np.load(lab.OUT / (mode + "_" + key + ".npz"), allow_pickle=False) as data:
        x = data["x"]
        pre = int(data["pre"])
        assert str(data["case"]) == key
    y = x[pre : pre + 1161]
    assert len(y) == 1161 and (y[:, 9] == MODES[mode]).all() and np.all(np.diff(y[:, 0]) == 1)
    z = y[:, [43, 73, 103, 133]].copy()
    if MODES[mode] >= 8:
        target = loads(key)
        cols = {"A": slice(0, 4), "R": slice(2, 4), "F": slice(0, 2)}[mode]
        z[::2, cols] = target[:, cols]
        z[1::2, cols] = 0.5 * (target[:-1, cols] + target[1:, cols])
    used = y[:, [41, 71, 101, 131]]
    assert np.max(abs(used - z)) < 0.101, (np.max(abs(used - z)), key, mode)
    if mode in ("z", "zp", "zj", "zpj"):
        assert 38 < np.mean(y[565:640, 7]) < 62
    else:
        assert not y[:, 7].any()
    a = lab.dynamic.table(x, pre).astype("float64").iloc[:1161].copy()
    for j, name in enumerate(["FL", "FR", "RL", "RR"]):
        a[name + "_native_Fz_N"] = a[name + "_Fz_N"]
        a[name + "_Fz_N"] = used[:, j]
    a["added_up_N"] = y[:, 7]
    return derive(a)


def execute(tasks):
    assert not s.SESSION.exists()
    for mode, n in tasks:
        assert mode in MODES and n in CENTRAL + CHECKS
        if MODES[mode] >= 8:
            loads(n)
    try:
        a = lab.start()
        for mode, n in tasks:
            a.p[22] = MODES[mode]
            if MODES[mode] >= 8:
                a.p[822000 : 822000 + 2324] = loads(n).ravel()
            lab.transient(a, mode + "_" + n, n)
            q = get(n, mode)
            mark = 1.92 + (0.966 if n.endswith("L") else 1.122)
            i = int(round(mark / 0.003))
            print(
                "Measured",
                mode,
                n,
                "out",
                round(abs(q.beta_deg[i]), 4),
                "yaw",
                round(abs(q.yaw_dps[i]), 3),
                "rear",
                round(q.rear_Fz_N[i], 1),
                "added up at 1.80",
                round(q.added_up_N[600], 1),
                flush=True,
            )
        a.p[22] = 0
        lab.reset(a)
    finally:
        if s.SESSION.exists():
            lab.finish()


if __name__ == "__main__":
    option = sys.argv[1]
    if option == "check":
        lab.check()
        ctrl = (
            (s.CAR / "data/script.lua").read_text(encoding="utf8")
            + "\n"
            + (s.ROOT / "checks/capture.lua").read_text()
        )
        print(
            "Staging checks",
            len(edit_controller(ctrl)),
            len(edit_app((s.ROOT / "checks/BenjaminBench27.lua").read_text(encoding="utf8"))),
        )
    elif option == "restore":
        lab.finish()
    else:
        assert option in ("test", "cross")
        keys = CENTRAL if option == "test" else CHECKS
        tasks = [
            (mode, n)
            for mode in sys.argv[2:]
            for n in keys
            if not (lab.OUT / (mode + "_" + n + ".npz")).exists()
        ]
        print("Pending", len(tasks), flush=True)
        if tasks:
            execute(tasks)
