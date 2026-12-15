"""Compute all comparisons from the immutable baseline and the diagnostic reruns."""

from pathlib import Path
from functools import lru_cache
import os, sys
import pandas as pd
import numpy as np
from cases import PRIMARY, CENTRAL, MODES

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "benjamin_balance_20261215"
os.environ["BB_WK"] = str(ROOT.parents[1] / "Benjamin-AC-2027")
sys.path.insert(0, str(BASE))
from samples import (
    derive,
    bob_input,
    ac_input,
    direction,
    wheels as wheels,
    V as V,
    G as G,
    LR as LR,
    CORNERS as CORNERS,
)
from rotation import measure
from events import stop
from experiment import input_at

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)


def save(d, key):
    d = pd.DataFrame(d)
    d.to_csv(OUT / (key + ".csv"), float_format="%.10g", index=False)
    return d


def data_path(model, flag, n):
    if model == "AC":
        return ROOT / "ac" / (flag + "_" + n + ".npz")
    return ROOT / "runs" / flag / "maneuvers" / (n + "_transient_fine.csv")


@lru_cache(maxsize=42)
def data(model, flag, n):
    if flag == "original":
        return bob_input(n) if model == "BobSim" else ac_input(n)
    f = data_path(model, flag, n)
    if model == "AC":
        from ac_inverse import get

        return get(n, flag)
    return derive(pd.read_csv(f))


def usable(u):
    return u.time_s.iloc[stop(u) - 1]


def time_at(n):
    # Same physical time for every variant. No model-specific realignment.
    b = data("BobSim", "original", n)
    r = measure(n, "BobSim", b)
    if r["hit"]:
        return r["primary_s"] + 0.042, "BobSim rotation confirmation"
    assert np.isfinite(r["warning_s"])
    return 0.006 * np.floor(r["warning_s"] / 0.006), "Last BobSim tick before 5 degrees"


def directed(u, n):
    s = direction(n)
    inner, outer = ("RL", "RR") if s == 1 else ("RR", "RL")
    t = u.time_s
    df = pd.DataFrame(
        dict(
            t_s=t - 1.92,
            steer_deg=u.hand_deg * s,
            gas_pct=u.gas * 100,
            beta_out_deg=-s * u.beta_deg,
            yaw_dps=s * u.yaw_dps,
            speed_mps=u.speed_mps,
            lat_g=s * u.lat_g,
            torque_Nm=u.torque_Nm,
            roll_deg=s * u.roll_deg,
            pitch_deg=u.pitch_deg,
            total_N=u.total_Fz_N,
            front_N=u.front_Fz_N,
            rear_N=u.rear_Fz_N,
            front_share_pct=u.balance_pct,
            inside_N=u[inner + "_Fz_N"],
            outside_N=u[outer + "_Fz_N"],
            inside_k_pct=100 * u[inner + "_kappa"],
            outside_k_pct=100 * u[outer + "_kappa"],
            dw_rps=u[inner + "_omega"] - u[outer + "_omega"],
            front_slip_deg=s * u.front_alpha_deg,
            rear_slip_deg=s * u.rear_alpha_deg,
            rear_delta_deg=-s * u.front_minus_rear_deg,
            front_lat_N=s * u.front_Fy_N,
            rear_lat_N=s * u.rear_Fy_N,
            inside_Fx_N=u[inner + "_Fx_N"],
            outside_Fx_N=u[outer + "_Fx_N"],
            inside_lateral_N=s * u[inner + "_Fy_N"],
            outside_lateral_N=s * u[outer + "_Fy_N"],
            min_Fz_N=u.min_load_N,
            load_excursions=u.out_Fz_N,
            inclination_excursions=u.out_ia_deg,
        )
    )
    df["rear_Fx_split_N"] = df.outside_Fx_N - df.inside_Fx_N
    df["rear_long_yaw_Nm"] = 0.5 * V["rear"]["track"] * df.rear_Fx_split_N
    return df


def aligned(u, t):
    i = round(t / u.time_s.iloc[1])
    assert abs(u.time_s.iloc[i] - t) < 1.0e-7
    return i


def names(model, n):
    yield "original"
    if model == "AC":
        for flag in MODES:
            if data_path(model, flag, n).is_file():
                yield flag
    else:
        for f in sorted((ROOT / "runs").iterdir()):
            if data_path(model, f.name, n).is_file():
                yield f.name


def comparison(partial=False):
    markers = []
    points = []
    errs = []
    traces = []
    baseline_qa = []
    percase = []
    for n in PRIMARY:
        tm, why = time_at(n)
        percase.append(dict(case=n, horizon_s=tm - 1.92, rule=why))
        for model in ["BobSim", "AC"]:
            other = "AC" if model == "BobSim" else "BobSim"
            target = data(other, "original", n)
            original = data(model, "original", n)
            dt = original.time_s.iloc[1]
            targetd = directed(target, n)
            assert min(usable(target), usable(original)) >= tm - 1.0e-7
            for flag in names(model, n):
                u = data(model, flag, n)
                s = direction(n)
                d = directed(u, n)
                r = measure(n, model, u, flag)
                cap = usable(u)
                is_transfer = flag in [
                    "A",
                    "R",
                    "F",
                    "Aj",
                    "Rj",
                    "Fj",
                    "M",
                    "D",
                    "Mi",
                    "Mo",
                    "motor",
                    "Rafter",
                    "Rhold",
                    "Rhalf",
                    "Rbefore",
                ]
                # A load donor must be inside its own recorded slip limits as well.
                if is_transfer:
                    cap = min(cap, usable(target))
                if flag == "Rself":
                    cap = min(cap, usable(original))
                jlast = round(cap / dt)
                assert jlast > 0
                assert np.isfinite(u.values).all()
                j0 = aligned(u, 1.92)
                assert (u.hand_deg.iloc[j0 : jlast + 1] * s - 18.0).abs().max() < 1.0e-5
                assert np.allclose(
                    u.gas.iloc[: jlast + 1],
                    [input_at(n, t)[0] for t in u.time_s.iloc[: jlast + 1]],
                    atol=1.0e-6,
                )
                assert u.brake.iloc[: jlast + 1].max() == 0
                entered = bool(r["hit"] and r["primary_s"] + 0.042 <= cap + 1.0e-7)
                ids = dict(case=n, side=n[-1], target_pct=float(n[5:-2]), simulation=model, mode=flag)
                warning = r["warning_s"] if r["warning_s"] <= cap + 1.0e-7 else np.nan
                markers.append(
                    {
                        **ids,
                        "valid_to_s": cap - 1.92,
                        "warning_s": warning - 1.92,
                        "rotation_s": r["elapsed_s"] if entered else np.nan,
                        "rotation_hit": int(entered),
                        "end": "complete" if cap >= 3.48 - 1.0e-7 else "censored",
                        "record_end_s": u.time_s.iloc[-1] - 1.92,
                        "first_tire_exit_s": r["first_slip_exit_s"] - 1.92,
                    }
                )
                for k, ts in [("start", 1.92), ("ramp_end", 2.28), ("common", 2.52), ("mark", tm)]:
                    row = {**ids, "point": k, "elapsed_s": ts - 1.92, "ok": int(cap >= ts - 1.0e-7)}
                    if row["ok"]:
                        i = aligned(u, ts)
                        row.update(d.iloc[i].to_dict())
                        if "added_up_N" in u:
                            row["added_up_N"] = u.added_up_N.iloc[i]
                        if "FL_native_Fz_N" in u:
                            row["actual_rear_N"] = u.RL_native_Fz_N.iloc[i] + u.RR_native_Fz_N.iloc[i]
                    points.append(row)
                end = min(tm, usable(target), cap)
                ticks = 1 + int((end - 1.92 + 1.0e-7) / 0.006)
                take = 1 if model == "BobSim" else 2
                tt = 3 - take
                q = d.iloc[j0 : j0 + take * ticks : take].reset_index(drop=True)
                jj = aligned(target, 1.92)
                goal = targetd.iloc[jj : jj + tt * ticks : tt].reset_index(drop=True)
                assert len(q) == len(goal) == ticks
                assert max(abs(q.t_s - goal.t_s)) < 1.0e-7
                cols = [
                    "beta_out_deg",
                    "yaw_dps",
                    "inside_k_pct",
                    "torque_Nm",
                    "rear_N",
                    "front_N",
                    "inside_N",
                    "dw_rps",
                    "rear_Fx_split_N",
                    "speed_mps",
                    "rear_delta_deg",
                    "roll_deg",
                ]
                e = q[cols] - goal[cols]
                stats = {
                    **ids,
                    "ticks": ticks,
                    "complete_to_mark": int(cap >= tm - 1.0e-7),
                    "last_s": q.t_s.iloc[-1],
                }
                for key in cols:
                    stats[key + "_rms"] = np.sqrt(np.mean(e[key] ** 2))
                    if stats["complete_to_mark"]:
                        stats[key + "_err"] = e[key].iloc[-1]
                errs.append(stats)
                if flag == "base":
                    b0 = directed(original, n)
                    b1 = b0.iloc[j0 : j0 + take * ticks : take].reset_index(drop=True)
                    assert len(q) == len(b1)
                    baseline_qa.append(
                        {**ids, **{k + "_max_diff": (q[k] - b1[k]).abs().max() for k in cols}}
                    )
                if n in CENTRAL:
                    traces.append(d.iloc[j0 : jlast + 1].assign(**ids))
    p = save(points, "points")
    e = save(errs, "against_other")
    save(percase, "markers")
    save(markers, "events")
    save(pd.concat(traces, ignore_index=True), "traces")
    b = save(baseline_qa, "baseline_repeat")
    z = e[e.complete_to_mark.eq(1)].copy()
    fields = [
        "beta_out_deg_err",
        "yaw_dps_err",
        "inside_k_pct_err",
        "torque_Nm_err",
        "beta_out_deg_rms",
        "yaw_dps_rms",
        "rear_N_rms",
        "speed_mps_rms",
        "inside_k_pct_rms",
    ]
    table = []
    for group in ["all", "L", "R", "central", "other"]:
        subset = {
            "all": z,
            "L": z[z.side.eq("L")],
            "R": z[z.side.eq("R")],
            "central": z[z.case.isin(CENTRAL)],
            "other": z[~z.case.isin(CENTRAL)],
        }[group]
        for (model, k), u in subset.groupby(["simulation", "mode"]):
            table.append(
                dict(group=group, simulation=model, mode=k, n=len(u), **u[fields].abs().mean().to_dict())
            )
    tab = save(table, "summary")
    print(
        tab[tab.group.eq("all")][["simulation", "mode", "n"] + fields[:6]].round(4).to_string(index=False)
    )
    print(
        "Baseline largest difference",
        b.groupby("simulation")[["beta_out_deg_max_diff", "yaw_dps_max_diff", "rear_N_max_diff"]].max(),
    )
    if not partial:
        assert b.beta_out_deg_max_diff.max() < 0.005 and b.yaw_dps_max_diff.max() < 0.05
        assert len(z[(z.simulation == "BobSim") & (z["mode"] == "A")]) == len(PRIMARY)
        assert len(z[(z.simulation == "AC") & (z["mode"] == "A")]) == len(PRIMARY)
        assert len(z[(z.simulation == "BobSim") & (z["mode"] == "TBL")]) == len(PRIMARY)
        offsets = (
            z[z.simulation.eq("BobSim")]
            .pivot(index="case", columns="mode", values="beta_out_deg_err")
            .abs()
        )
        assert (offsets.TBL < offsets.original).all()
    return tab, p, e


if __name__ == "__main__":
    comparison("--partial" in sys.argv)
