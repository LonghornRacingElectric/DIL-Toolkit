"""Static weight and load resolution checks. Geometry and all forces are in SI units."""

import numpy as np
import pandas as pd
from diagnose import data, save, wheels, V, G, LR, CORNERS, PRIMARY, OUT
from samples import read_pair

M, MS = V["mass"], V["sprung"]
FRONT = V["front_fraction"]


def static():
    arm = V["sprung_cg"][0] - V["cg"][0]
    pitch = arm * MS * G
    hump = (M - MS) * G * (-V["cg"][0] - LR * 0.5)
    assert np.isclose(-pitch, hump)
    rows = []
    component = []
    for n in ["coast", "corner_L", "corner_R"]:
        b, a, *_ = read_pair(n)
        mask = (b.time_s >= 1.62) & (b.time_s < 1.92)
        assert mask.sum() == 50
        b = b[mask]
        a = a[mask]
        H = np.radians(wheels(b, "heading_deg"))
        X = (wheels(b, "Fx_N") * np.cos(H) - wheels(b, "Fy_N") * np.sin(H)).sum(axis=1)
        Y = b.front_Fy_N + b.rear_Fy_N
        pitch_angle = np.radians(b.pitch_deg)
        roll = np.radians(b.roll_deg)
        Ysupport = MS / M * np.tan(roll) * Y
        Xsupport = -MS / M * np.tan(pitch_angle) * X / np.cos(roll)
        gravity = MS * G * (1 - 1 / (np.cos(roll) * np.cos(pitch_angle)))
        load_b = b.total_Fz_N.mean()
        load_a = a.total_Fz_N.mean()
        df = a.front_Fz_N.mean() - b.front_Fz_N.mean()
        dr = a.rear_Fz_N.mean() - b.rear_Fz_N.mean()
        resid = M * G - b.total_Fz_N - Ysupport - Xsupport - gravity
        assert abs(resid.mean()) < 0.01
        share = dr - (1 - FRONT) * (df + dr)
        z = (
            data("BobSim", "p", "coast")
            if n == "coast"
            else data("BobSim", "p", "drive36_L" if n.endswith("L") else "drive32_R")
        )
        zi = z[(z.time_s >= 1.62) & (z.time_s < 1.92)]
        rows.append(
            dict(
                case=n,
                mass=V["mass"],
                sprung=MS,
                static_weight_N=M * G,
                bob_total_N=load_b,
                ac_total_N=load_a,
                bob_front_N=b.front_Fz_N.mean(),
                ac_front_N=a.front_Fz_N.mean(),
                bob_rear_N=b.rear_Fz_N.mean(),
                ac_rear_N=a.rear_Fz_N.mean(),
                total_diff_N=df + dr,
                front_diff_N=df,
                rear_diff_N=dr,
                heave_from_lateral_N=Ysupport.mean(),
                heave_from_longitudinal_N=Xsupport.mean(),
                heave_gravity_N=gravity.mean(),
                bob_vertical_residual_N=resid.mean(),
                ac_minus_weight_N=load_a - M * G,
                rear_diff_from_total_N=(1 - FRONT) * (df + dr),
                rear_diff_beyond_total_N=share,
                sprung_offset_m=arm,
                gravity_pitch_Nm=pitch,
                pitch_equivalent_transfer_N=-pitch / LR,
                with_pitch_check_rear_N=zi.rear_Fz_N.mean(),
                residual_to_ac_with_pitch_check_N=a.rear_Fz_N.mean() - zi.rear_Fz_N.mean(),
            )
        )
        delta = (wheels(a, "Fz_N") - wheels(b, "Fz_N")).mean(axis=0)
        t = delta.sum() * np.array(V["Fz"]) / np.sum(V["Fz"])
        bx = np.repeat((delta - t).reshape(2, 2).mean(axis=1), 2)
        for j, corner in enumerate(CORNERS):
            component.append(
                dict(
                    case=n,
                    corner=corner,
                    bob_N=wheels(b, "Fz_N")[:, j].mean(),
                    ac_N=wheels(a, "Fz_N")[:, j].mean(),
                    difference_N=delta[j],
                    T_total_N=t[j],
                    B_balance_N=bx[j],
                    L_transfer_N=delta[j] - t[j] - bx[j],
                )
            )
    s = save(rows, "heave_pitch")
    d = save(component, "bias")
    assert abs(s.iloc[0].residual_to_ac_with_pitch_check_N) < 0.2
    print(
        s[
            [
                "case",
                "total_diff_N",
                "rear_diff_N",
                "heave_from_lateral_N",
                "rear_diff_beyond_total_N",
                "residual_to_ac_with_pitch_check_N",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    t = pd.read_csv(OUT / "points.csv")
    test = t[(t.point == "start") & (t.simulation == "BobSim") & (t["mode"] == "TBL")]
    assert len(test) == len(PRIMARY)
    return s, d


if __name__ == "__main__":
    static()
