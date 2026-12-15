"""Check the R20 force calculation against the exact AC tire states and same-tick commands."""

from pathlib import Path
import numpy as np
import pandas as pd
from targets import MF, c
from cases import PRIMARY

r = Path("/cause/results")
base = Path("/balance/ac")
out = []
state_changes = []
for n in PRIMARY:
    timing = pd.read_csv(r / "markers.csv").set_index("case")
    dt = timing.loc[n, "horizon_s"]
    with np.load(base / (n + ".npz"), allow_pickle=False) as z:
        js = int(z["pre"]) + 640
        x = z["x"][js : js + int(round(dt / 0.003)) + 1].astype(float)
        assert z["mode"] == 1 and z["mirror"] == 0 and z["case"] == n
    assert (x[:, 38] == 1).all()
    b = pd.read_csv(Path("/balance/bob/maneuvers") / (n + "_transient_fine.csv"))
    b = b[(b.time_s >= 1.92) & (b.time_s <= 1.92 + dt + 1.0e-8)].reset_index(drop=True)
    assert np.allclose(b.time_s - 1.92, np.arange(len(b)) * 0.006)
    assert len(x) == len(b) * 2 - 1
    turn = 1 if n.endswith("_L") else -1
    for i, corner in enumerate(["RL", "RR"]):
        w = x[:, 100 + i * 30 : 130 + i * 30]
        assert np.all(w[:, 2] == 1)
        side = w[:, 18:21]
        v = w[:, 21:24]
        # The instrumented pad has a constant world up normal. The side and velocity
        # vectors are world coordinates in AC. Use a horizontal rolling direction.
        vx = (side[:, 0] * v[:, 2] - side[:, 2] * v[:, 0]) / np.sqrt(1.0 - side[:, 1] ** 2)
        f = w[:, 3]
        alpha = w[:, 27]
        k = w[:, 28]
        gamma = np.arcsin(side[:, 1])
        assert f.min() >= c["FZMIN"] and f.max() <= c["FZMAX"]
        assert k.min() >= c["KPUMIN"] and k.max() <= c["KPUMAX"] and min(vx) > 1
        assert alpha.min() >= c["ALPMIN"] and alpha.max() <= c["ALPMAX"]
        fx, fy, _, _, mz = MF.evaluate(f, alpha, k, gamma, vx)
        row = dict(
            case=n,
            corner=corner,
            samples=len(w),
            last_s=dt,
            fmin_N=min(f),
            fmax_N=max(f),
            min_inc_deg=np.rad2deg(min(gamma)),
            max_inc_deg=np.rad2deg(max(gamma)),
            outside_ia=int(np.sum((gamma < c["CAMMIN"]) | (gamma > c["CAMMAX"]))),
        )
        for key, err in [("Fx_N", fx + w[:, 10]), ("Fy_N", fy - w[:, 11]), ("Mz_Nm", mz - w[:, 29])]:
            row[key + "_max"] = np.max(abs(err))
            row[key + "_rms"] = np.sqrt(np.mean(err**2))
            row[key + "_p95"] = np.percentile(abs(err), 95)
        out.append(row)
        # Partial derivatives at the source states. Only the normal load changes in this calculation.
        # The 3 ms AC states at even ticks are synchronous with the 6 ms BobSim output.
        z2 = b[corner + "_Fz_N"].values
        a2 = np.deg2rad(b[corner + "_alpha_deg"].values)
        k2 = b[corner + "_kappa"].values
        g2 = -np.deg2rad(b[corner + "_camber_deg"].values)
        for model, force, alpha0, slip, incl, load2 in [
            ("BobSim", z2, a2, k2, g2, f[::2]),
            ("AC", f[::2], alpha[::2], k[::2], gamma[::2], z2),
        ]:
            xx, yy = MF.evaluate(force, alpha0, slip, incl)[:2]
            if model == "BobSim":
                assert np.max(abs(xx - b[corner + "_Fx_N"].values)) < 0.0002
                assert np.max(abs(yy - b[corner + "_Fy_N"].values)) < 0.0002
            else:
                assert np.max(abs(xx - fx[::2])) < 1.0e-5
                assert np.max(abs(yy - fy[::2])) < 1.0e-5
            xx2, yy2 = MF.evaluate(load2, alpha0, slip, incl)[:2]
            # Same test with only kappa changed to the other car's value. Do not add the effects.
            slip2 = k[::2] if model == "BobSim" else k2
            xs, ys = MF.evaluate(force, alpha0, slip2, incl)[:2]
            eps = 0.0001
            kplus = np.minimum(slip + eps, c["KPUMAX"])
            kminus = np.maximum(slip - eps, c["KPUMIN"])
            dxp, dyp = MF.evaluate(force, alpha0, kplus, incl)[:2]
            dxm, dym = MF.evaluate(force, alpha0, kminus, incl)[:2]
            target = "inside" if (i == 0) == (turn == 1) else "outside"
            for point, j in (("start", 0), ("ramp_end", 60), ("common", 100), ("mark", len(z2) - 1)):
                state_changes.append(
                    dict(
                        case=n,
                        simulation=model,
                        corner=corner,
                        location=target,
                        point=point,
                        elapsed_s=j * 0.006,
                        Fz_N=force[j],
                        alpha_deg=np.degrees(alpha0[j]) * turn,
                        signed_ia_deg=np.degrees(incl[j]),
                        slip_pct=100 * slip[j],
                        Fx_N=xx[j],
                        Fy_turn_N=yy[j] * turn,
                        donor_Fz_N=load2[j],
                        Fx_change_load_only_N=xx2[j] - xx[j],
                        Fy_turn_change_load_only_N=(yy2[j] - yy[j]) * turn,
                        donor_slip_pct=slip2[j] * 100,
                        Fx_change_slip_only_N=xs[j] - xx[j],
                        Fy_turn_change_slip_only_N=turn * (ys[j] - yy[j]),
                        dFx_N_per_slip_point=0.01 * (dxp[j] - dxm[j]) / (kplus[j] - kminus[j]),
                        dFy_turn_N_per_slip_point=0.01 * turn * (dyp[j] - dym[j]) / (kplus[j] - kminus[j]),
                    )
                )
pd.DataFrame(state_changes).to_csv(r / "local_forces.csv", index=False, float_format="%.10g")
q = pd.DataFrame(out)
q.to_csv(r / "same_state.csv", index=False, float_format="%.10g")
print("Wheel samples", q.samples.sum(), "IA flagged", q.outside_ia.sum())
for key in ["Fx_N", "Fy_N", "Mz_Nm"]:
    print(
        key,
        "pooled RMS",
        np.sqrt(np.average(q[key + "_rms"] ** 2, weights=q.samples)),
        "max abs",
        q[key + "_max"].max(),
    )
print(
    q[["case", "corner", "fmin_N", "fmax_N", "Fx_N_rms", "Fy_N_rms", "Mz_Nm_rms"]]
    .head()
    .to_string(index=False)
)
