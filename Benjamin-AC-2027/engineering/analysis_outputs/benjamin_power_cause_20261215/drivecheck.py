"""Reconstruct differential torque from wheel speeds and impulses, compare with both implemented laws."""

from diagnose import save, PRIMARY, data, time_at, aligned, directed, V, BASE, ROOT
from samples import direction
import numpy as np

P = V["driveline"]["pDriveline"]
R = V["tire"]["UNLOADED_RADIUS"]
B = V["rear"]["track"] * 0.5
J = V["rear"]["spin"] + P["halfshaftLeftJEquivalent"]
Jrot = (P["diffInputRotorJ"] + V["driveline"]["pMotor"]["rotorJ"]) * P["finalDriveRatio"] ** 2
assert P["halfshaftLeftJEquivalent"] == P["halfshaftRightJEquivalent"]
assert abs(J - 0.04) < 1.0e-9 and P["diff_driveSideTorqueSign"] == 1


def clutch(dw, shaft):
    # Differential1D sign referred to the inside output. Negative heat-generating torque
    # slows an overspeeding inside wheel and adds torque to the outside wheel.
    ramp = np.where(shaft >= 0, P["diff_lockFractionAccel"], P["diff_lockFractionDecel"])
    capacity = np.minimum(P["diff_T_capacity_max"], P["diff_T_preload"] + 0.5 * ramp * np.abs(shaft))
    z = dw / P["diff_w_transition"]
    kd = P["diff_kineticFrictionRatio"]
    f = capacity * (kd + (1 - kd) * np.exp(-z * z)) * np.tanh(-z) - P["diff_c_viscous"] * dw
    return np.clip(f, -capacity, capacity)


def stats(n, model, flag):
    q = data(model, flag, n)
    a, b = map(lambda t: aligned(q, t), [1.92, time_at(n)[0]])
    u = directed(q, n).iloc[a : b + 1].reset_index(drop=True)
    sign = direction(n)
    keys = ["case", "simulation", "mode"]
    rec = dict(zip(keys, [n, model, flag]))
    t = u.t_s.to_numpy()
    dw = u.dw_rps.to_numpy()
    delta = t[-1] - t[0]
    motor = u.torque_Nm.values
    inner, outer = u.inside_Fx_N.values, u.outside_Fx_N.values
    if model == "AC":
        # Use the target force for interval j. The native readout in the same row is from j-1.
        file = BASE / "ac" / (n + ".npz") if flag == "original" else ROOT / "ac" / (flag + "_" + n + ".npz")
        with np.load(file, allow_pickle=False) as w:
            start = int(w["pre"]) + a
            x = w["x"][start : start + b - a + 1].astype(float)
        target_speed = x[:-1, [109, 139]]
        initial_speed = x[:-1, [100, 130]]
        actual_speed = x[1:, [100, 130]]
        dt = 0.003
        Fx = -x[:-1, [110, 140]]
        Fy = x[:-1, [111, 141]]
        assert np.allclose(Fx, -x[1:, [104, 134]], atol=1.0e-5, rtol=0)
        assert np.allclose(Fy, x[1:, [105, 135]], atol=1.0e-5, rtol=0)
        assert x[:, 13].max() < 120
        rec["max_spin_tracking_rps"] = np.max(abs(target_speed - actual_speed))
        rec["max_Fx_tracking_N"] = np.max(abs(Fx + x[1:, [104, 134]]))
        rec["max_Fy_tracking_N"] = np.max(abs(Fy - x[1:, [105, 135]]))
        rec["max_tensor_Nm"] = x[:, 13].max()
        rec["cap_margin_Nm_per_rps"] = J * 0.5 / (dt / 24)
        speed_accel = (target_speed - initial_speed) / dt
        dwdot = sign * (speed_accel[:, 0] - speed_accel[:, 1])
        shaft = motor[:-1] - Jrot * np.mean(speed_accel, axis=1)
        fsplit = sign * (Fx[:, 1] - Fx[:, 0])
        lock_observed = 0.5 * (J * dwdot - R * fsplit)
        # 24 substeps across a native interval. Trapezoidal dw is an approximation here.
        dm = dw[:-1] + 0.5 * dt * dwdot
        lock_predicted = clutch(dm, shaft)
        rec["max_input_shaft_Nm"] = np.max(abs(shaft))
        rec["min_input_shaft_Nm"] = np.min(shaft)
        rec["max_mean_mode_residual_Nm"] = np.max(
            abs(shaft - R * Fx.sum(axis=1) - 2 * J * speed_accel.mean(axis=1))
        )
        rec["dw_tracking_impulse_Nms"] = (
            B
            * J
            / R
            * sign
            * np.sum((actual_speed[:, 0] - target_speed[:, 0]) - (actual_speed[:, 1] - target_speed[:, 1]))
        )
        lock_int = lock_observed.sum() * dt
        spin_int = dwdot.sum() * dt
        split_int = B * fsplit.sum() * dt
    else:
        fsplit = outer - inner
        shaft = motor - Jrot * (motor - R * (outer + inner)) / (2 * J + Jrot)
        dwdot = np.gradient(dw, t, edge_order=2)
        lock_observed = 0.5 * (J * dwdot - R * fsplit)
        lock_predicted = clutch(dw, shaft)
        lock_int = np.trapezoid(lock_predicted, t)
        spin_int = dw[-1] - dw[0]
        split_int = B * np.trapezoid(fsplit, t)
    rec.update(
        mark_s=t[-1],
        inside_minus_outside_start_rps=dw[0],
        inside_minus_outside_end_rps=dw[-1],
        lock_estimate_rms_Nm=np.sqrt(np.mean((lock_predicted - lock_observed) ** 2)),
        lock_estimate_max_Nm=np.max(abs(lock_predicted - lock_observed)),
        lock_to_outer_mean_Nm=-lock_int / delta,
        lock_to_outer_end_Nm=-lock_predicted[-1],
        lock_yaw_impulse_Nms=-2 * B * lock_int / R,
        spin_yaw_impulse_Nms=B * J * spin_int / R,
        split_yaw_impulse_Nms=split_int,
        yaw_impulse_error_Nms=split_int - (B / R) * (J * spin_int - 2 * lock_int),
    )
    where = np.where(dw > 0)[0]
    if where.size:
        k = where[0]
        assert k > 0
        rec["speed_crossover_s"] = t[k - 1] + (t[k] - t[k - 1]) * (-dw[k - 1]) / (dw[k] - dw[k - 1])
    assert abs(rec["yaw_impulse_error_Nms"]) < 0.15
    return rec


def main():
    rows = [
        stats(n, model, k) for n in PRIMARY for model in ["BobSim", "AC"] for k in ["original", "A", "R"]
    ]
    q = save(rows, "driveline")
    d = q[q["mode"].eq("original")].copy()
    s = d[d.simulation.eq("AC")].set_index("case").drop(columns=["simulation", "mode"]) - d[
        d.simulation.eq("BobSim")
    ].set_index("case").drop(columns=["simulation", "mode"])
    s = save(
        s[
            [
                "speed_crossover_s",
                "lock_yaw_impulse_Nms",
                "spin_yaw_impulse_Nms",
                "split_yaw_impulse_Nms",
                "yaw_impulse_error_Nms",
            ]
        ].reset_index(),
        "ac_minus_bob_drive",
    )
    print(s.round(4).to_string(index=False))
    print(
        d[
            [
                "lock_estimate_rms_Nm",
                "lock_estimate_max_Nm",
                "max_spin_tracking_rps",
                "max_mean_mode_residual_Nm",
                "max_tensor_Nm",
                "max_input_shaft_Nm",
                "min_input_shaft_Nm",
            ]
        ]
        .abs()
        .max()
    )
    assert abs(d.max_spin_tracking_rps).max() < 0.002
    assert (s.split_yaw_impulse_Nms < 0).all()
    assert d.lock_estimate_rms_Nm.max() < 0.15


if __name__ == "__main__":
    main()
