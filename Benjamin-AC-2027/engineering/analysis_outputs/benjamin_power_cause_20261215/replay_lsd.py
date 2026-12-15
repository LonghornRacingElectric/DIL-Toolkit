"""Replay the released DIL's own Lua rear axle under LuaJIT, using recorded AC states.
The angle, spin, forces and slip channels independently test the reconstruction.
No game process is required. The trace contains reconstructed, not logged, substeps.
"""

import hashlib, json
from pathlib import Path
from lupa import luajit21
import numpy as np
import pandas as pd
from cases import PRIMARY

ROOT = Path(__file__).resolve().parent
S = ROOT.parent / "benjamin_balance_20261215"
W = ROOT.parents[1] / "Benjamin-AC-2027"
REPLAY = ROOT / "replay"
REPLAY.mkdir(exist_ok=True)
OUT = ROOT / "results"
car = W / "out/assettocorsa/content/cars/lhre_benjamin27_r20/data/script.lua"
proof = json.loads((ROOT / "ac/manifest.json").read_text())
assert proof["driver_script"] == hashlib.sha256(car.read_bytes()).hexdigest()
src = car.read_text(encoding="utf8")
assert src.count("local loss=config.defaults.loss_rpm_W") == 1
# No rewrite of the Lua functions. Supply only the wheel channels and intercept the original lock return.
code = (
    r"""
local ph0={wheels={},controllerInputs={}}
local ac={accessCarPhysics=function() return ph0 end, getCarWheelSurface=function(i) return {grip=1} end}
local function vec3(x,y,z) return {x=x,y=y,z=z} end
"""
    + src.split("local loss=config.defaults.loss_rpm_W")[0]
    + r"""
local log,idx={},0
local actual=lock
lock=function(dw,t,h)
    local f=actual(dw,t,h)
    log[idx+1]=dw; log[idx+2]=t; log[idx+3]=f
    idx=idx+3
    return f
end
local function set(i,w,f,ax,ay,az,vx,vy,vz)
    ph0.wheels[i]={angularSpeed=w,load=f,contactNormal=vec3(0,1,0),
           side=vec3(ax,ay,az),velocity=vec3(vx,vy,vz)}
end
local function init()
  wheels[2]={u=0,v=0,right=false}; wheels[3]={u=0,v=0,right=true}
end
local function advance(dt,t,save,refine)
    local n=refine or config.substeps
    local h=dt/n
    prepare(2,dt,h);prepare(3,dt,h)
    local l,r=wheels[2],wheels[3]
    idx=0
    for j=1,n do rear(l,r,h,t*g,0) end
    if save then
       return l.w,r.w,l.fx/n,r.fx/n,l.fy/n,r.fy/n,l.k/n,r.k/n,l.alpha,r.alpha,unpack(log,1,idx)
    end
end
return set,advance,init,actual,config.substeps,Jr,Jdrive,g,R
"""
)
runtime = luajit21.LuaRuntime(unpack_returned_tuples=True, register_eval=False, register_builtins=False)
feed, step, start, apply, nsub, J, Jrot, gear, radius = runtime.execute(code)
assert nsub == 24 and J == 0.04
timing = pd.read_csv(OUT / "markers.csv").set_index("case")


def replay(n, mode):
    # Let tire states equilibrate for the full 1.92 s before the comparison.
    original = mode == "original"
    file = S / "ac" / (n + ".npz") if original else ROOT / "ac" / (mode + "_" + n + ".npz")
    end = 640 + round(timing.loc[n, "horizon_s"] / 0.003)
    with np.load(file, allow_pickle=False) as z:
        p = int(z["pre"])
        x = z["x"][p : p + end + 1].astype("float64")
        assert str(z["case"]) == n and int(z["mode"]) == 1 and not int(z["mirror"])
    assert len(x) == end + 1 and np.all(np.diff(x[:, 0]) == 1) and np.all(x[:, [102, 132, 38]] == 1)
    assert not x[:, 5].any() and np.all(x[:, 3] == 2)
    start()
    records = []
    for i, y in enumerate(x[:-1]):
        for w, k in [(2, 100), (3, 130)]:
            feed(w, y[k], y[k + (3 if original else 1)], *y[k + 18 : k + 24])
        row = step(y[2], y[26], i >= 640)
        if i >= 640:
            records.append(row)
    buf = np.asarray(records)
    sub = buf[:, 10:].reshape(-1, nsub, 3)
    x = x[640:]
    actual = x[:-1, [109, 139, 110, 140, 111, 141, 128, 158, 127, 157]].copy()
    actual[:, 2:4] *= -1
    err = abs(buf[:, :10] - actual)
    result = dict(case=n, mode=mode, intervals=len(sub), substeps=len(sub) * nsub)
    for key, e in zip(["spin_rad_s", "Fx_N", "Fy_N", "kappa", "alpha_rad"], np.hsplit(err, 5)):
        result["max_" + key] = np.max(e)
        result["rms_" + key] = np.sqrt(np.mean(e**2))
    # Independently infer the clutch action from the logged rear wheel impulse.
    dw0 = x[:-1, 100] - x[:-1, 130]
    dw1 = x[:-1, 109] - x[:-1, 139]
    estimate = 0.5 * (J * (dw1 - dw0) / x[:-1, 2] + radius * (actual[:, 2] - actual[:, 3]))
    de = sub[:, :, 2].mean(axis=1) - estimate
    result.update(
        max_lock_impulse_residual_Nm=np.max(abs(de)),
        rms_lock_impulse_residual_Nm=np.sqrt(np.mean(de**2)),
        max_native_target_miss_rad_s=np.max(abs(x[1:, [100, 130]] - actual[:, :2])),
    )
    assert np.isfinite(buf).all()
    assert np.max(abs(sub[:, 0, 0] - dw0)) < 1e-8
    np.savez_compressed(REPLAY / (mode + "_" + n + ".npz"), samples=sub, dt=x[0, 2])
    return result


def refine(n):
    # Preserve the measured center motion, applied motor torque, load, inclination and 3 ms clock.
    # Release the angular velocities after pickup to test integration and actual spin tracking separately.
    with np.load(S / "ac" / (n + ".npz"), allow_pickle=False) as z:
        p = int(z["pre"])
        x = z["x"][p : p + 640 + round(timing.loc[n, "horizon_s"] / 0.003)].astype(float)
    with np.load(REPLAY / ("original_" + n + ".npz"), allow_pickle=False) as z:
        ref = z["samples"][:, :, 2].mean(axis=1)
    solved = {}
    for count in (24, 48, 96, 192):
        start()
        last = None
        signals = []
        for i, y in enumerate(x):
            for w, k in [(2, 100), (3, 130)]:
                omega = y[k] if i <= 640 else last[w - 2]
                feed(w, omega, y[k + 3], *y[k + 18 : k + 24])
            last = step(y[2], y[26], i >= 640, count if i >= 640 else 24)
            if i >= 640:
                assert len(last) == 10 + 3 * count
                signals.append([last[0], last[1], np.mean(last[12::3])])
        solved[count] = np.array(signals)
    solved[0] = np.column_stack([x[640:, 109], x[640:, 139], ref])
    rows = []
    for low, high in [(0, 24), (24, 48), (48, 96), (96, 192), (24, 192)]:
        err = solved[low] - solved[high]
        rows.append(
            dict(
                case=n,
                from_steps=low,
                to_steps=high,
                intervals=len(err),
                rms_lock_Nm=np.sqrt(np.mean(err[:, 2] ** 2)),
                max_lock_Nm=max(abs(err[:, 2])),
                rms_spin_rad_s=np.sqrt(np.mean(err[:, :2] ** 2)),
                max_spin_rad_s=np.max(abs(err[:, :2])),
            )
        )
    return rows


def bob_to_lua(n):
    q = pd.read_csv(S / "bob/maneuvers" / (n + "_transient_fine.csv"))
    q = q[(q.time_s >= 1.92) & (q.time_s <= 1.92 + timing.loc[n, "horizon_s"] + 1e-8)]
    dw = q.RL_omega - q.RR_omega
    shaft = q.torque_Nm - Jrot * (q.torque_Nm - radius * (q.RL_Fx_N + q.RR_Fx_N)) / (2 * J + Jrot)
    z = np.array([(w, t, apply(w, t, 0.003 / nsub)) for w, t in zip(dw, shaft)])
    np.savez_compressed(REPLAY / ("bob_" + n + ".npz"), samples=z, dt=0.006)


if __name__ == "__main__":
    table = []
    for n in PRIMARY:
        for mode in ("original", "R", "A"):
            table.append(replay(n, mode))
        bob_to_lua(n)
    q = pd.DataFrame(table)
    q.to_csv(OUT / "lua_replay.csv", index=False, float_format="%.10g")
    print(runtime.lua_implementation, q.substeps.sum())
    print(q.filter(regex="^max_").max())
    assert q.max_spin_rad_s.max() < 0.001 and q.max_Fx_N.max() < 0.1 and q.max_Fy_N.max() < 0.1
    assert q.max_lock_impulse_residual_Nm.max() < 0.01
    free = pd.DataFrame([row for n in PRIMARY for row in refine(n)])
    free.to_csv(OUT / "spin_integration.csv", index=False, float_format="%.10g")
    print(
        free.groupby(["from_steps", "to_steps"])[["rms_lock_Nm", "max_lock_Nm", "max_spin_rad_s"]]
        .max()
        .to_string()
    )
