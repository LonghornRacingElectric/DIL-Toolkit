"""Independent nominal load transfer screens. No simulator loads are inputs to the predictions."""

import numpy as np
import pandas as pd
from measure import PRIMARY, V, FR, TF, TR, W, WB, OUT, BASE, save, ac_input, bob_input
from events import stop

H = V["cg"][2]


def forward():
    rows = []
    for name in ["coast", "rolling", "brake", "corner_L", "corner_R"] + PRIMARY:
        if name in ["rolling", "brake"]:
            desc = "straight plateau"
            t0, t1 = 1.002, 1.602
        elif name in PRIMARY:
            # Common post-ramp window ending before the earliest diagnostic comparison time.
            desc = "power"
            t0, t1 = 2.460, 2.610
        else:
            desc = "before pickup" if name != "coast" else "steady straight"
            t0, t1 = 1.620, 1.920
        traces = {"BobSim": bob_input(name), "AC": ac_input(name)}
        if (BASE / "ac" / ("off_" + name + ".npz")).exists():
            traces["AC off"] = ac_input(name, "off")
        for sim, a in traces.items():
            assert a.time_s.iloc[stop(a) - 1] >= t1 - 1e-7
            d = a[(a.time_s >= t0 - 1e-7) & (a.time_s <= t1 + 1e-7)].copy()
            if sim != "BobSim":
                d = d.iloc[::2]
            assert np.allclose(d.time_s, np.arange(t0, t1 + 0.00001, 0.006))
            q = d.mean(numeric_only=True)
            xfer = W * H * q.acc_g / WB
            expected = W * (1 - FR) + xfer
            r = q.rear_Fz_N - expected
            e = q.total_Fz_N - W
            st = q.rear_Fz_N - q.total_Fz_N * (1 - FR) - xfer
            assert abs(st + (1 - FR) * e - r) < 1e-6
            rows.append(
                dict(
                    case=name,
                    regime=desc,
                    model=sim,
                    t0_s=t0,
                    t1_s=t1,
                    ax_body_g=q.acc_g,
                    ay_body_g=q.lat_g,
                    pitch_span_deg=d.pitch_deg.max() - d.pitch_deg.min(),
                    roll_span_deg=d.roll_deg.max() - d.roll_deg.min(),
                    nominal_transfer_N=xfer,
                    ideal_rear_N=expected,
                    measured_rear_N=q.rear_Fz_N,
                    measured_front_N=q.front_Fz_N,
                    rear_minus_nominal_N=r,
                    total_less_weight_N=e,
                    rear_error_from_total_N=(1 - FR) * e,
                    rear_error_beyond_total_N=st,
                    shift_per_1mm_CG_height_N=xfer / (1000 * H),
                    nominal_rear_error_equivalent_moment_Nm=WB * r,
                    min_load_N=d.min_load_N.min(),
                )
            )
    d = save(rows, "longitudinal")
    print(
        d[(d.regime != "power") | d.case.isin(["drive36_L", "drive32_R"])][
            [
                "case",
                "model",
                "ax_body_g",
                "pitch_span_deg",
                "ideal_rear_N",
                "measured_rear_N",
                "rear_minus_nominal_N",
                "rear_error_beyond_total_N",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    return d


def lateral():
    raw = pd.read_csv(OUT / "paired_steady.csv")
    ac = pd.read_csv(OUT / "ac_steady.csv")
    rows = []
    for sim, who in [("AC", "ac"), ("BobSim", "bob"), ("AC off", "off")]:
        if who == "off":
            q = ac[ac.group.eq("offhold")]
        else:
            q = raw.rename(
                columns={
                    w + "_" + who: w for w in [n + "_N" for n in ["FL", "FR", "RL", "RR"]] + ["lat_g"]
                }
            )
        for _, a in q.iterrows():
            sign = np.sign(a.h)
            # Half the difference removes any change to the axle sum.
            f = 0.5 * (a.FR_N - a.FL_N) * sign
            r = 0.5 * (a.RR_N - a.RL_N) * sign
            roll = f * TF + r * TR
            demand = abs(a.lat_g) * W * H
            rows.append(
                dict(
                    model=sim,
                    v=a.v,
                    h=a.h,
                    lat_g=abs(a.lat_g),
                    front_N_per_g=f / abs(a.lat_g),
                    rear_N_per_g=r / abs(a.lat_g),
                    front_share_pct=100 * f / (f + r),
                    nominal_roll_Nm=demand,
                    from_given_loads_Nm=roll,
                    relative_deviation_pct=100 * (roll / demand - 1),
                    apparent_arm_mm=1000 * roll / (abs(a.lat_g) * W),
                )
            )
    t = save(rows, "lateral")
    print(t[(t.v == 16) & t.h.isin([18, -18, 36, -32])].round(3).to_string(index=False))
    return t


if __name__ == "__main__":
    forward()
    lateral()
