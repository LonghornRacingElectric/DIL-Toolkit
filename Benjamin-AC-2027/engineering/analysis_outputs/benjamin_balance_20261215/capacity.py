"""Counterfactual MF diagnostics on recorded states only. No alternate feedback to either simulator."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from targets import MF, c

root = Path("/balance/results")
alpha_lim = np.degrees(c["ALPMAX"])


def vectors(d, key):
    return d[[a + "_" + key for a in ("FL", "FR", "RL", "RR")]].to_numpy()


def analyse(d):
    z = vectors(d, "Fz_N")
    alpha = vectors(d, "alpha_deg")
    k = vectors(d, "kappa")
    gamma = -np.radians(vectors(d, "camber_deg"))
    h = np.radians(vectors(d, "heading_deg"))
    speed = d.speed_mps.values
    s = d.side.values[:, None]
    assert not (d.out_slip > 0).any()
    q = d[
        [
            key
            for key in [
                "model",
                "v",
                "side",
                "h",
                "case",
                "mark",
                "time_s",
                "lat_g",
                "out_Fz_N",
                "out_ia_deg",
            ]
            if key in d
        ]
    ].copy()
    for axis, sel in [("front", slice(0, 2)), ("rear", slice(2, 4))]:
        # Translate both angles in the turn direction by the same amount.
        # Keep differential slip, load, inclination, kappa and wheel orientation fixed.
        sa = s * alpha[:, sel]

        def force(dtheta=0.0, load=None, ratios=None):
            if load is None:
                load = z[:, sel]
            if ratios is None:
                ratios = k[:, sel]
            t = h[:, sel]
            if np.ndim(dtheta) > 0:
                sa2 = sa[:, None, :] + dtheta[:, :, None]
                fx, fy, *_ = MF.evaluate(
                    load[:, None, :],
                    np.radians(sa2 * s[:, :, None]),
                    ratios[:, None, :],
                    gamma[:, None, sel],
                    speed[:, None, None],
                )
                return s * np.sum(fy * np.cos(t[:, None, :]) + fx * np.sin(t[:, None, :]), axis=-1)
            fx, fy, *_ = MF.evaluate(
                load, np.radians(s * (sa + dtheta)), ratios, gamma[:, sel], speed[:, None]
            )
            return s[:, 0] * np.sum(fy * np.cos(t) + fx * np.sin(t), axis=1)

        here = force()
        # Positive shifts indicate what is available from further slip without changing other states.
        # The opposite bound permits a peak that has already been passed.
        lo = -np.min(sa, axis=1)
        hi = alpha_lim - np.max(sa, axis=1)
        # Cover the current pose even when one tire has not taken up positive slip yet.
        steps = np.linspace(0.0, 1.0, 501)[None, :]
        grid = np.minimum(0.0, lo)[:, None] * (1 - steps) + hi[:, None] * steps
        grid = np.column_stack([np.zeros(len(sa)), grid])
        fy = force(grid)
        peak = fy.max(axis=1)
        shift = grid[np.arange(len(d)), np.argmax(fy, axis=1)]
        remaining = np.where(grid >= 0.0, fy, -np.inf).max(axis=1) - here
        slope = (force(0.05) - force(-0.05)) / 0.10
        no_drive = force(ratios=0.0 * k[:, sel])
        obs = s[:, 0] * d[axis + "_Fy_N"].to_numpy()
        assert np.isfinite(fy).all()
        q[axis + "_N"] = here
        q[axis + "_replay_minus_log_N"] = here - obs
        q[axis + "_peak_N"] = peak
        q[axis + "_pct_peak"] = 100 * here / peak
        q[axis + "_remaining_N"] = remaining
        q[axis + "_dFy_N_per_deg"] = slope
        q[axis + "_shift_to_peak_deg"] = shift
        q[axis + "_no_long_slip_delta_N"] = no_drive - here
        # Swap only the two loads at a matched command or timestamp. Keep everything else fixed.
        key = ["v", "side", "h"] if "case" not in d else ["case", "mark"]
        alt = d[key].assign(model=np.where(d.model == "AC", "BobSim", "AC"))
        other = alt.merge(d, on=key + ["model"], validate="1:1", how="left")
        zalt = vectors(other, "Fz_N")[:, sel]
        assert np.isfinite(zalt).all()
        q[axis + "_load_swap_delta_N"] = force(load=zalt) - here
    return q


if __name__ == "__main__":
    for name in sys.argv[1:] or ["steady", "power_states"]:
        data = pd.read_csv(root / (name + ".csv"))
        if name == "power_states":
            # Apply diagnostics only before either model leaves the represented slip range.
            valid = data.groupby(["case", "mark"]).out_slip.transform("max") == 0
            data = data[valid].reset_index(drop=True)
        q = pd.concat([analyse(u) for _, u in data.groupby("side")], ignore_index=True)
        q.to_csv(root / (name + "_reserve.csv"), index=False, float_format="%.9g")
        print(name, len(q), "rows. Replay vs logged peak absolute residuals (N)")
        print(
            q.groupby("model")[["front_replay_minus_log_N", "rear_replay_minus_log_N"]].agg(
                lambda x: x.abs().max()
            )
        )
        if name == "steady":
            p = q.loc[q.lat_g.abs().groupby([q.model, q.v, q.side]).idxmax()]
            p.to_csv(root / "limit_reserve.csv", index=False, float_format="%.9g")
            print(
                p[
                    [
                        "model",
                        "v",
                        "side",
                        "front_pct_peak",
                        "rear_pct_peak",
                        "front_remaining_N",
                        "rear_remaining_N",
                        "front_dFy_N_per_deg",
                        "rear_dFy_N_per_deg",
                    ]
                ]
                .round(2)
                .to_string(index=False)
            )
