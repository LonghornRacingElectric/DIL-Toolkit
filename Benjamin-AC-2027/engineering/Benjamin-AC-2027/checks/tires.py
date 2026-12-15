"""Compare the kernel extracted from the shipped car against Docker reference outputs."""

import json, sys, math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import *
from assemble import make


def check(module):
    runtime = module.LuaRuntime(unpack_returned_tuples=True)
    script = (CAR / "data/script.lua").read_text(encoding="utf8").strip()
    assert script == make().strip()
    runtime.compile(script)
    runtime.compile((CAR / "extension/dashboard.lua").read_text(encoding="utf8"))
    # No second Lua implementation. Stop immediately before grabbing the game's physics handle.
    body = script[: script.index("local ph=ac.accessCarPhysics()")]
    mod = runtime.execute(body + "\nreturn r20")
    force = mod["force"]
    f = np.genfromtxt(INPUT / "r20.csv", delimiter=",", skip_header=1, usecols=range(9))
    grid = np.c_[f[:, 0], np.radians(f[:, 2]), f[:, 3], np.radians(f[:, 1]), np.full(len(f), 10.0)]
    z = np.load(INPUT / "r20_check.npz")
    x, y = z["inputs"], z["outputs"]
    na = int(z["n_inside"])
    nb = na + int(z["n_negative"])
    lengths = mod["lengths"](667.0, 0.0)
    report = {"engine": runtime.lua_implementation, "lengths_667_m": lengths}
    for name, cases, expected in [
        ("grid", grid, f[:, 4:9]),
        ("inside", x[:na], y[:na]),
        ("negative_camber", x[na:nb], y[na:nb]),
        ("edge", x[nb:], y[nb:]),
    ]:
        out = np.array([force(*p) for p in cases])
        d = abs(out - expected)
        print(report["engine"], name, len(out), "max deviation", d.max(axis=0))
        report[name] = dict(
            count=len(out),
            max_abs_Fx_Fy_Mx_My_Mz=d.max(axis=0).tolist(),
            rms=np.sqrt(np.mean(d * d, axis=0)).tolist(),
        )
        if not np.isfinite(out).all() or d.max() > 1e-6:
            w = np.unravel_index(np.argmax(d), d.shape)[0]
            raise AssertionError((cases[w], expected[w], out[w]))
    return report


if __name__ == "__main__":
    from lupa import luajit21, lua51

    dump(
        RESULT / "kernel_check.json",
        {
            "script_sha256": sha(CAR / "data/script.lua"),
            "input_npz": sha(INPUT / "r20_check.npz"),
            "grid": sha(INPUT / "r20.csv"),
            "component_tests": [check(i) for i in (luajit21, lua51)],
        },
    )
