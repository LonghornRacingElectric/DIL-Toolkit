"""Independent radius targets. AC uses a three-station pilot local map, then a fresh measured confirmation hold."""

import sys
import numpy as np
import pandas as pd
from samples import AC, BOB, STEER, COMMON, derive, ac_steady, save


def targets():
    q = pd.read_csv(BOB / "radii.csv")
    q = q[
        q.target_g.isin([0.4, 0.6, 0.8, 0.9, 1.0, 1.1, 1.15, 1.17])
        | ((q.side == 1) & q.target_g.isin([1.20, 1.22]))
    ]
    assert len(q) == 36 and q.residual.max() < 1.0e-6
    assert abs(q.lat_g.abs() - q.target_g).max() < 1.0e-7
    return q.sort_values(["target_g", "radius_m", "side"], ascending=[True, True, False])


def tag(r):
    return "r%d_%s_g%03d" % (round(r.radius_m * 1000), "L" if r.side == 1 else "R", round(r.target_g * 100))


def pilot(r):
    d = np.interp(
        r.target_g,
        [0.4, 0.8, 1.0, 1.10, 1.15, 1.17, 1.2, 1.22],
        [0.55, 0.75, 0.9, 1.35, 1.85, 2.3, 2.9, 3.6],
    )
    h = abs(r.hand_deg) + d * np.array([-1.45, -0.45, 0.55])
    return (r.side * h).round(6).tolist()


def estimate(r):
    q = ac_steady(AC / ("pilot_" + tag(r) + ".npz"))
    u = np.array([r.side * m["target_hand_deg"] for m in q])
    g = np.array([r.side * m["lat_g"] for m in q])
    assert np.min(np.diff(g)) > 0, (tag(r), g)
    if not g[0] <= r.target_g <= g[-1]:
        raise ValueError(("unbracketed target", tag(r), g, u))
    # Solve local g(h) in handwheel space. Verify by a new independent hold.
    p = np.polyfit(u - u[1], g - r.target_g, 2)
    candidates = [
        t.real + u[1] for t in np.roots(p) if abs(t.imag) < 1.0e-8 and u[0] <= t.real + u[1] <= u[-1]
    ]
    assert len(candidates) == 1
    return round(r.side * candidates[0], 6), np.polyval(np.polyder(p), candidates[0] - u[1])


def confirmation(r):
    name = tag(r)
    h, slope = estimate(r)
    row = ac_steady(AC / ("confirm_" + name + ".npz"))[0]
    assert abs(row["target_hand_deg"] - h) < 0.0002
    return row, slope


def refine(r):
    row, slope = confirmation(r)
    return round(row["target_hand_deg"] + (r.side * r.target_g - row["lat_g"]) / slope, 6)


def tasks(group):
    out = []
    for r in targets().itertuples():
        key = group + "_" + tag(r)
        if group == "pilot":
            h = pilot(r)
        elif group == "confirm":
            h = [estimate(r)[0]]
        elif group == "adjust":
            row, slope = confirmation(r)
            if (
                abs(abs(row["lat_g"]) - r.target_g) < 0.00035
                and abs(abs(row["lat_g"]) - r.target_g) / slope < 0.025
            ):
                continue
            h = [refine(r)]
        else:
            raise ValueError(group)
        out.append(("hold", (key, r.speed_mps, h, 1, 0, group != "pilot")))
    return out


def summary():
    b = targets().reset_index(drop=True)
    a = []
    pilots = []
    for r in b.itertuples():
        trial = tag(r)
        row, slope = confirmation(r)
        f = AC / ("adjust_" + trial + ".npz")
        if f.exists():
            row = ac_steady(f)[0]
            assert abs(row["target_hand_deg"] - refine(r)) < 2.0e-4
        row["slope_g_per_handdeg"] = slope
        a.append(row)
        pilots += ac_steady(AC / ("pilot_" + trial + ".npz"))
    save(pilots, "circle_pilots")
    a = pd.DataFrame(a)
    columns = [k for k in COMMON if k != "yaw_dps"]
    paired = []
    for model, z in [("BobSim", b), ("AC", a)]:
        q = derive(z[columns])
        q["model"] = model
        q["side"] = b.side
        q["target_radius_m"] = b.radius_m
        q["target_g"] = b.target_g
        q["radius_m"] = q.speed_mps / abs(q.yaw_rps)
        q["radius_err_m"] = q.radius_m - b.radius_m
        q["lat_err_g"] = abs(q.lat_g) - q.target_g
        q["speed_err_mps"] = q.speed_mps - b.speed_mps
        q["trial"] = z.trial if model == "AC" else ""
        q["sd_g"] = z.lat_g_sd if model == "AC" else np.nan
        q["estimated_hand_residual_deg"] = q.lat_err_g / z.slope_g_per_handdeg if model == "AC" else 0.0
        q["hand_abs_deg"] = q.hand_deg.abs()
        q["road_deg"] = q.hand_abs_deg / STEER
        paired.append(q)
    q = pd.concat(paired, ignore_index=True)
    grad = []
    for (model, rad, s), u in q.groupby(["model", "target_radius_m", "side"]):
        p = u.set_index("target_g")
        for lo, hi in [(0.4, 0.8), (0.8, 1.1), (1.1, 1.17)]:
            x = p.loc[lo]
            y = p.loc[hi]
            # Report observed excess steer using measured speed and curvature, plus
            # handwheel secants over the nominal targets to show raw steering effort.
            grad.append(
                dict(
                    model=model,
                    radius_m=rad,
                    side=s,
                    from_g=lo,
                    to_g=hi,
                    K_deg_per_g=s * (y.excess_deg - x.excess_deg) / (abs(y.lat_g) - abs(x.lat_g)),
                    mean_steer_K_deg_per_g=s
                    * ((y.front_angle_deg - y.geom_deg) - (x.front_angle_deg - x.geom_deg))
                    / (abs(y.lat_g) - abs(x.lat_g)),
                    hand_deg_per_g=(y.hand_abs_deg - x.hand_abs_deg) / (hi - lo),
                    road_deg_per_g=(y.road_deg - x.road_deg) / (hi - lo),
                )
            )
    g = save(grad, "circle_gradients")
    save(q, "circles")
    diff = q.pivot(index=["side", "target_radius_m", "target_g"], columns="model", values="hand_abs_deg")
    diff["AC_minus_Bob_deg"] = diff.AC - diff.BobSim
    save(diff.reset_index(), "circle_hand")
    print(
        "Max errors",
        q[["speed_err_mps", "radius_err_m", "lat_err_g", "estimated_hand_residual_deg"]]
        .abs()
        .max()
        .round(6)
        .to_dict(),
    )
    print("Max |handwheel difference|", abs(diff.AC_minus_Bob_deg).max())
    print(
        g.pivot(index=["radius_m", "side", "model"], columns="from_g", values="K_deg_per_g")
        .round(3)
        .to_string()
    )
    assert (g.K_deg_per_g > 0).all()
    assert (abs(q.radius_err_m) < q.target_radius_m * 0.002).all()
    assert q.estimated_hand_residual_deg.abs().max() < 0.08


if __name__ == "__main__":
    if len(sys.argv) > 1:
        import ac_lab

        work = tasks(sys.argv[1])
        print(len(work), "trials", flush=True)
        if work:
            ac_lab.execute(work)
    else:
        summary()
