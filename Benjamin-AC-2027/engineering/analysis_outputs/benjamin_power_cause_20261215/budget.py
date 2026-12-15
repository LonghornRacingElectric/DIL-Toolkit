"""Resolve the measured load gap during pickup. This is a companion to the steady equilibrium checks."""

import numpy as np
import pandas as pd
from diagnose import save, time_at, BASE, PRIMARY
from loads import read_pair, MS, M, G, wheels, FRONT


def run(n):
    b, a, *_ = read_pair(n)
    tm, _ = time_at(n)
    ix = (b.time_s >= 1.92 - 1e-7) & (b.time_s <= tm + 1.0e-7)
    with np.load(BASE / "ac" / (n + ".npz"), allow_pickle=False) as z:
        start = int(z["pre"])
        up = z["x"][start : start + 2 * len(b) : 2, 12].astype(float)[ix.to_numpy()]
    b, a = b[ix], a[ix]
    H = np.radians(wheels(b, "heading_deg"))
    x = (wheels(b, "Fx_N") * np.cos(H) - wheels(b, "Fy_N") * np.sin(H)).sum(axis=1)
    y = b.front_Fy_N + b.rear_Fy_N
    pitch = np.radians(b.pitch_deg)
    phi = np.radians(b.roll_deg)
    ypart = MS / M * np.tan(phi) * y
    xpart = -MS / M * np.tan(pitch) * x / np.cos(phi)
    grav = MS * G * (1 - 1 / (np.cos(phi) * np.cos(pitch)))
    total = a.total_Fz_N - b.total_Fz_N
    rear = a.rear_Fz_N - b.rear_Fz_N
    front = a.front_Fz_N - b.front_Fz_N
    resid_b = M * G - b.total_Fz_N - ypart - xpart - grav
    resid_a = a.total_Fz_N - M * G + up
    assert np.allclose(total, ypart + xpart + grav + resid_b + resid_a - up)
    assert np.allclose(total, rear + front)
    return pd.DataFrame(
        dict(
            case=n,
            t_s=b.time_s - 1.92,
            bob_sum_Fz_N=b.total_Fz_N,
            ac_sum_Fz_N=a.total_Fz_N,
            total_gap_N=total,
            front_gap_N=front,
            rear_gap_N=rear,
            nominal_rear_part_N=(1 - FRONT) * total,
            rear_beyond_nominal_N=rear - (1 - FRONT) * total,
            bob_roll_deg=b.roll_deg,
            bob_pitch_deg=b.pitch_deg,
            bob_Fy_N=y,
            bob_Fx_N=x,
            bob_lateral_support_N=ypart,
            bob_longitudinal_support_N=xpart,
            bob_gravity_projection_N=grav,
            ac_longitudinal_correction_N=up,
            bob_residual_N=resid_b,
            ac_residual_N=resid_a,
            total_less_lateral_N=total - ypart,
        )
    )


if __name__ == "__main__":
    a = pd.concat([run(n) for n in PRIMARY], ignore_index=True)
    a = save(a, "vertical_budget")
    q = a.groupby("case", sort=False).last().reset_index()
    save(q, "budget_at_mark")
    print("Total gap range, N", a.total_gap_N.min(), a.total_gap_N.max())
    print(
        "Ac minus Bob total, less lateral projection RMS, peak N",
        np.sqrt(np.mean(a.total_less_lateral_N**2)),
        a.total_less_lateral_N.abs().max(),
    )
    print(
        q[["case", "t_s", "total_gap_N", "rear_gap_N", "bob_lateral_support_N", "total_less_lateral_N"]]
        .round(3)
        .to_string(index=False)
    )
