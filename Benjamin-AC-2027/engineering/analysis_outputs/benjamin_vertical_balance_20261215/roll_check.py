"""Estimate the extra overturning couple due to AC's known, artificial frame forces on a level pad.
A check on the applied terms and measured contact locations, not a prediction of physical load split.
"""

import numpy as np
import pandas as pd
from measure import BASE, OUT, MS, M, MU, W, V, TF, TR, save

up = np.array([0.0, 1.0, 0.0])


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def dot(a, b):
    return np.sum(a * b, axis=-1)


def read(row):
    with np.load(BASE / "ac" / (row.case + ".npz"), allow_pickle=False) as d:
        x = d["x"].astype(float)
        te = float(d["delay"]) + row.station * float(d["period"])
        sel = np.flatnonzero((x[:, 1] > te - 0.68) & (x[:, 1] <= te))
        # Contact points and forces refer to the preceding pose. Each interval uses the recorded hub motions.
        a = x[sel - 1]
        b = x[sel]
    assert np.all(a[:, 38] == int(row.group != "offhold"))
    assert np.max(abs(b[:, [65, 95, 125, 155]])) < 1e-5
    sc = np.sign(row.h)
    head = unit(a[:, 31:34] - a[:, 32:33] * up)
    left = np.cross(up, head)
    ups = a[:, 28:31]
    hubs = a[:, 40:].reshape(-1, 4, 30)
    data = b[:, 40:].reshape(-1, 4, 30)
    xyz = hubs[:, :, 12:15]
    patches = data[:, :, 24:27]
    cg = (MS * a[:, 16:19] + np.einsum("nij,i->nj", xyz, MU)) / M
    app = (
        a[:, 16:19]
        + (V["sprung_cg"][0] * -1 + V["cg"][0]) * a[:, 31:34]
        + (V["cg"][2] - V["sprung_cg"][2]) * ups
    )
    yr = dot(patches - cg[:, None, :], left[:, None, :])
    yu = dot(xyz - cg[:, None, :], left[:, None, :])
    normal = data[:, :, 3]
    avgheight = cg[:, 1]
    # The unit side points left. The native longitudinal force has opposite sign.
    ahead = unit(np.cross(hubs[:, :, 18:21], up))
    directions = np.cross(up, ahead)
    F = -data[:, :, 4:5] * ahead + data[:, :, 5:6] * directions
    total_Fy = dot(F.sum(axis=1), left)
    # This pad has unit grip. No contact or low-speed fades can trigger here.
    assert np.min(hubs[:, :, 3]) > 5 and np.max(hubs[:, :, 3]) < 1400
    assert np.min(hubs[:, :, 3].sum(axis=1)) > 0.85 * W and np.min(a[:, 8]) > 6
    base = ups - up * ups[:, 1:2]
    assert np.linalg.norm(base, axis=1).max() < 0.04 and ups[:, 1].min() > 0.99
    extra = base * (W * a[:, 38:39])
    Fy_add = dot(extra, left)
    extra_n = np.clip(hubs[:, :, 4] * dot(ahead, ups[:, None, :]), -45, 45) * MS / M * a[:, 38:39]
    assert np.max(abs(np.linalg.norm(extra, axis=1) - a[:, 10])) < 0.001
    assert np.max(abs(extra_n.sum(axis=1) - a[:, 12])) < 0.001
    coupling = -app[:, 1] * Fy_add + (yu * extra_n).sum(axis=1)

    # Compute the change of total lateral momentum per tick by differentiating world velocities.
    def momentum(y):
        pro = MS * (y[:, 19:20] * y[:, 34:37] + y[:, 20:21] * y[:, 28:31] + y[:, 21:22] * y[:, 31:34])
        return pro + np.einsum("nij,i->nj", y[:, 40:].reshape(-1, 4, 30)[:, :, 21:24], MU)

    lateral = dot((momentum(b) - momentum(a)) / 0.003, left)
    netRoll = -(yr * normal).sum(axis=1)
    rollNominal = (normal[:, 1] - normal[:, 0]) * TF / 2 + (normal[:, 3] - normal[:, 2]) * TR / 2

    def avg(q):
        return np.mean(q) * sc

    return dict(
        case=row.case,
        group=row.group,
        v=row.v,
        h=row.h,
        lat_g=abs(row.lat_g),
        cg_height_mm=1000 * avgheight.mean(),
        suspension_tire_roll_Nm=avg(netRoll),
        nominal_track_roll_Nm=avg(rollNominal),
        lateral_force_from_tires_N=avg(total_Fy),
        lateral_script_N=avg(Fy_add),
        dPy_dt_N=avg(lateral),
        lateral_closure_N=avg(total_Fy + Fy_add - lateral),
        lateral_inertia_roll_Nm=avg(avgheight * lateral),
        lateral_script_couple_Nm=avg(-app[:, 1] * Fy_add),
        vertical_script_couple_Nm=avg((yu * extra_n).sum(axis=1)),
        script_couple_Nm=avg(coupling),
        script_relative_pct=100 * avg(coupling) / avg(avgheight * lateral),
        remaining_Nm=avg(netRoll - avgheight * lateral - coupling),
    )


if __name__ == "__main__":
    a = pd.read_csv(OUT / "ac_steady.csv")
    d = save([read(z) for z in a.itertuples()], "ac_roll")
    print(
        d.groupby("group")[["script_relative_pct", "lateral_closure_N", "remaining_Nm"]]
        .agg(["min", "mean", "max"])
        .round(3)
        .to_string()
    )
    print(d[(d.v == 16) & d.h.isin([18, 36, -18, -32])].round(3).to_string(index=False))
