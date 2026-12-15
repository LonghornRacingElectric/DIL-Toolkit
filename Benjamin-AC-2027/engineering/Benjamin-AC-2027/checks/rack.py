"""Virtual-work check of the native steering output on the flat lab surface.
Calculate the driver's generalized torque at fixed jounce. No motorized wheel needed.
"""

from pathlib import Path
import numpy as np, sys, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import *

f = V["front"]
mm = f["steer"]["rack_travel_per_rev_m"]
wc = np.array(f["pickups"]["wheel_center_m"])


def unit(x):
    return x / np.linalg.norm(x, axis=1)[:, None]


def dot(a, b):
    return (a * b).sum(axis=1)


def steering(x):
    x = x.astype(np.float64)
    z = x[:-1]
    h = -120 * z[:, 6]
    torque = np.zeros(len(z))
    no_moment = torque.copy()
    gains = []
    for i, s in enumerate([1, -1]):
        a = 40 + i * 30
        w = z[:, a : a + 30]
        nx, ny = w[:, 15:18], w[:, 18:21]
        nz = np.cross(nx, ny)
        center = w[:, 12:15]

        def point(name):
            dx, dy, dz = np.array(f["pickups"][name]) - wc
            return center + nx * dx + ny * dy * s + nz * dz

        lo, hi, tie = point("lower_o_m"), point("upper_o_m"), point("tie_o_m")
        axis = unit(hi - lo)
        dx, dy, dz = np.array(f["steer"]["rack_pickup_m"]) - wc
        p = z[:, 16:19]
        rack = (
            p
            + z[:, 31:34] * (XF + dx)
            + z[:, 34:37] * ((dy + wc[1]) * s + mm * h[:, None] / 360)
            + z[:, 28:31] * (R - V["Fz"][i] / K - H + dz)
        )
        rod = tie - rack
        gain = dot(rod, z[:, 34:37]) / dot(rod, np.cross(axis, tie - lo)) * mm / (2 * np.pi)
        gains.append(gain)
        # AC reports last-tick force and contact coordinates with current wheel pose.
        wn = x[1:, a : a + 30]
        up = np.array([0.0, 1.0, 0.0])
        ahead = unit(np.cross(ny, up))
        force = -wn[:, 4, None] * ahead + wn[:, 5, None] * np.cross(up, ahead) + wn[:, 3, None] * up
        arm = wn[:, 24:27] - lo
        mech = dot(np.cross(arm, force), axis) * gain
        no_moment += mech
        torque += mech + w[:, 29] * axis[:, 1] * gain
    return pd.DataFrame(
        dict(
            time=z[:, 1],
            hand=h,
            ffb=z[:, 11],
            torque=torque,
            geometry_only=no_moment,
            left_gain=gains[0],
            right_gain=gains[1],
        )
    )


def run(folder):
    cases = []
    for path in sorted(folder.glob("turns_*.npz")):
        rec = np.load(path)
        data = steering(rec["x"])
        for k, ha in enumerate(rec["hand"]):
            t = rec["delay"] + (k + 1) * rec["period"]
            subset = data[data.time.between(t - 0.68, t)]
            row = subset.mean().to_dict()
            row.update(speed_mps=float(rec["v"]), target_deg=ha)
            cases.append(row)
    d = pd.DataFrame(cases)
    rate = d.ffb.to_numpy()
    for col in ["torque", "geometry_only"]:
        val = d[col].to_numpy()
        scale = np.dot(rate, val) / np.dot(val, val)
        print(
            col,
            "correlation",
            np.corrcoef(rate, val)[0, 1],
            "internal output/Nm",
            scale,
            "rms residual % of peak",
            np.sqrt(np.mean((rate - val * scale) ** 2)) / abs(rate).max() * 100,
        )
    d.to_csv(folder / "rack.csv", index=False, float_format="%.8g")
    print(d.loc[abs(d.target_deg).isin([0, 6, 18, 22, 29, 45])].round(4).to_string(index=False))


if __name__ == "__main__":
    run(RESULT / "runs" / sys.argv[1])
