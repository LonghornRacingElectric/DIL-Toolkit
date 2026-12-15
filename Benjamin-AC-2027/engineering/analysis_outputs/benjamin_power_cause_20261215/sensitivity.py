"""Check the size and direction of the effect at common clocks and at the predeclared case anchors."""

import numpy as np
import pandas as pd
from diagnose import OUT, PRIMARY, save


def tables():
    points = pd.read_csv(OUT / "points.csv")
    errors = pd.read_csv(OUT / "against_other.csv")
    events = pd.read_csv(OUT / "events.csv")
    stock = points[points["mode"] == "original"].set_index(["simulation", "case", "point"])
    fields = ["beta_out_deg", "yaw_dps", "rear_N", "inside_k_pct", "torque_Nm"]
    totals = []
    singles = []
    for (model, flag, point), g in points.groupby(["simulation", "mode", "point"]):
        alt = "AC" if model == "BobSim" else "BobSim"
        assert not g.case.duplicated().any()
        g = g[g.ok == 1].set_index("case")
        if g.empty:
            continue
        a = stock.loc[(alt, slice(None), point), :].droplevel([0, 2]).loc[g.index]
        b = stock.loc[(model, slice(None), point), :].droplevel([0, 2]).loc[g.index]
        assert (a.ok.eq(1) & b.ok.eq(1)).all()
        assert (g.elapsed_s - a.elapsed_s).abs().max() < 1e-7
        delta = g[fields] - a[fields]
        stockdelta = b[fields] - a[fields]
        if point == "mark":
            test = errors[
                (errors.simulation == model) & (errors["mode"] == flag) & (errors.complete_to_mark == 1)
            ].set_index("case")
            assert len(test) == len(g)
            for key in fields:
                assert np.allclose(test.loc[g.index, key + "_err"], delta[key], atol=3.0e-6)
        ds = delta.beta_out_deg.abs()
        db = stockdelta.beta_out_deg.abs()
        totals.append(
            dict(
                simulation=model,
                mode=flag,
                point=point,
                n=len(g),
                improved=int((ds < db).sum()),
                baseline_MAE_deg=db.mean(),
                beta_MAE_deg=ds.mean(),
                beta_median_abs_deg=ds.median(),
                beta_max_abs_deg=ds.max(),
                beta_change_from_own_MAE_deg=(g.beta_out_deg - b.beta_out_deg).abs().mean(),
                beta_signed_mean_deg=delta.beta_out_deg.mean(),
                yaw_MAE_dps=delta.yaw_dps.abs().mean(),
                inside_k_MAE_pct=delta.inside_k_pct.abs().mean(),
                rear_MAE_N=delta.rear_N.abs().mean(),
                torque_MAE_Nm=delta.torque_Nm.abs().mean(),
            )
        )
        if point == "mark" and flag in [
            "original",
            "A",
            "R",
            "Rbefore",
            "Rafter",
            "Rhold",
            "Rself",
            "Rhalf",
            "Rfixed",
            "TBL",
            "motor",
            "z",
            "p",
            "j",
        ]:
            for name, row in g.iterrows():
                singles.append(
                    dict(
                        case=name,
                        simulation=model,
                        mode=flag,
                        t_s=row.t_s,
                        beta_deg=row.beta_out_deg,
                        stock_deg=b.loc[name, "beta_out_deg"],
                        goal_deg=a.loc[name, "beta_out_deg"],
                        change_deg=row.beta_out_deg - b.loc[name, "beta_out_deg"],
                        error_deg=delta.loc[name, "beta_out_deg"],
                        baseline_error_deg=stockdelta.loc[name, "beta_out_deg"],
                    )
                )
    d = save(totals, "sensitivity")
    k = save(singles, "individual")
    for who, flags in [
        ("AC", ["A", "R"]),
        ("BobSim", ["A", "R", "TBL", "Rafter", "Rbefore", "Rhold", "Rhalf", "Rself", "Rfixed", "motor"]),
    ]:
        for flag in flags:
            rows = d[d.simulation.eq(who) & d["mode"].eq(flag)]
            assert len(rows) == 4 and (rows.n == len(PRIMARY)).all(), (flag, rows)
            if flag in ["A", "R", "TBL"]:
                assert rows.loc[rows.point == "mark", "improved"].iloc[0] == len(PRIMARY)
    a = k.query("simulation=='BobSim'").pivot(index="case", columns="mode", values="beta_deg")
    assert max(abs(a.Rself - a.original)) < 0.005
    b = stock.xs(("BobSim", "mark"), level=(0, 2)).beta_out_deg
    t = stock.xs(("AC", "mark"), level=(0, 2)).beta_out_deg
    assert (b > t).all()
    assert np.all((a.R < a.Rhalf) & (a.Rhalf < a.original))
    print("Largest self replay error", max(abs(a.Rself - a.original)))
    print("Mean sideslip errors at each clock")
    print(
        d[
            (d.n == len(PRIMARY))
            & d["mode"].isin(
                [
                    "original",
                    "R",
                    "A",
                    "Rhalf",
                    "Rhold",
                    "Rafter",
                    "Rbefore",
                    "TBL",
                    "Rfixed",
                    "motor",
                    "z",
                    "p",
                    "j",
                ]
            )
        ]
        .pivot(index=["simulation", "mode"], columns="point", values="beta_MAE_deg")
        .round(4)
    )
    # Use both reference and changed event times only when an event is visible in each window.
    original = events[events["mode"].eq("original")].pivot(
        index="case", columns="simulation", values="rotation_s"
    )
    p = events[events["mode"].isin(["R", "A", "Rafter", "Rhold", "TBL"])].pivot(
        index="case", columns=["simulation", "mode"], values="rotation_s"
    )
    pairs = original.copy()
    pairs["baseline_gap_ms"] = 1000 * (original.AC - original.BobSim)
    for model, flag in p.columns:
        other = "AC" if model == "BobSim" else "BobSim"
        pairs[model + "_" + flag + "_s"] = p[(model, flag)]
        pairs[model + "_" + flag + "_minus_" + other + "_ms"] = 1000 * (p[(model, flag)] - original[other])
    save(pairs.reset_index(), "timing")
    print("Cases with a marker on both stock traces", pairs.baseline_gap_ms.count())


if __name__ == "__main__":
    tables()
