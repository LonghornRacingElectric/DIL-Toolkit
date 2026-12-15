"""Identical open-loop release during a developing slide, with fixed handwheel."""

import numpy as np
from samples import ac_input, bob_input, save, direction
from experiment import PULSE
from rotation import measure
from events import stop


def run():
    rows = []
    for n in PULSE:
        s = direction(n)
        dt = int(n[5:8]) * 0.01
        tstart = 1.92 + dt
        matched = "drive36_L" if s == 1 else "drive32_R"
        for model, fn in [("BobSim", bob_input), ("AC", ac_input)]:
            d = fn(n)
            c = fn(matched)
            side = s
            m = measure(n, model, d)
            post = d.iloc[: stop(d)].copy()
            assert post.time_s.iloc[-1] >= tstart - 1.0e-7
            v = post.loc[post.time_s >= tstart - 1.0e-7]
            beta = -s * v.beta_deg
            end = v.time_s.iloc[-1]
            before = d.iloc[: len(d[d.time_s <= tstart + 1.0e-7])]
            assert len(c) >= len(before)
            delta_pre = (
                before[["speed_mps", "beta_deg", "yaw_dps"]].values
                - c.iloc[: len(before)][["speed_mps", "beta_deg", "yaw_dps"]].values
            )
            t5 = m["warning_s"]
            complete = abs(end - 4.08) < 1.0e-6
            v2 = v.loc[v.time_s >= end - 0.12]
            after = m["primary_s"]
            rec = dict(
                case=n,
                model=model,
                side=side,
                release_from_pickup_s=dt,
                release_s=tstart,
                target_pct=d.gas.max() * 100,
                pre_match_max_beta_error_deg=abs(delta_pre[:, 1]).max(),
                pre_match_max_yaw_err_dps=abs(delta_pre[:, 2]).max(),
                at_release_mps=v.speed_mps.iloc[0],
                at_release_out_deg=beta.iloc[0],
                at_release_yaw_dps=s * v.yaw_dps.iloc[0],
                last_included_s=end,
                complete=int(complete),
                max_after_lift_deg=max(beta),
                max_after_yaw_dps=max(s * v.yaw_dps),
                min_inside_N=v.min_load_N.min(),
                warning_s=t5,
                rear_marker_s=after,
                first_out_slip_s=m["first_slip_exit_s"],
                first_beta8_s=m["first_beta8_s"],
                end_out_deg=beta.iloc[-1] if complete else np.nan,
                mean_final_out_deg=-s * v2.beta_deg.mean() if complete else np.nan,
                mean_final_yaw_dps=s * v2.yaw_dps.mean() if complete else np.nan,
                marker=m["state"],
            )
            rows.append(rec)
    q = save(rows, "power_lift")
    print(
        q[
            [
                "case",
                "model",
                "at_release_out_deg",
                "max_after_lift_deg",
                "end_out_deg",
                "marker",
                "first_out_slip_s",
                "first_beta8_s",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    print(
        "Max deviation from power case before release",
        q[["pre_match_max_beta_error_deg", "pre_match_max_yaw_err_dps"]].max(),
    )


if __name__ == "__main__":
    run()
