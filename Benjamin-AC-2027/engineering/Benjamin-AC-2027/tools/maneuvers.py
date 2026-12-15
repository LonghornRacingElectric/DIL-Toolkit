"""Time-domain comparisons, run in a pinned BobSim container with no AC files.
Rigid shaft approximation. The direct model is integrated as a stiff continuous ODE.
"""

from reference import *
from reference import _body_to_world_rotation
from scenes import SCENES, command
from scipy.integrate import solve_ivp
import time

ctrl = VEH["controller_defaults"]
vcu = VEH["driveline"]["pVCU"]
br = VEH["brakes"]["front_bias"]
coeff = 0.5 * ctrl["combined_brake_Nm"] * np.array([br, br, 1 - br, 1 - br])
rpm_tab, loss_tab = np.array(ctrl["loss_rpm_W"]).T


def shaft_torque(w, gas):
    w = abs(w)
    rpm = w * 30 / np.pi
    if rpm >= motor["rpm_max_peak"]:
        return 0.0
    request = min(vcu["tau_max"] * gas * max(w, vcu["w_eps"]), vcu["P_max_mot"])
    # Modelica.Math.Vectors.interpolate is linear including endpoint extrapolation.
    loss = np.interp(rpm, rpm_tab, loss_tab) + max(rpm - rpm_tab[-1], 0) * (loss_tab[-1] - loss_tab[-2]) / (
        rpm_tab[-1] - rpm_tab[-2]
    )
    delivered = max(0.0, min(motor["P_mech_peak"], motor["eta_mot"] * request - loss))
    return min(
        motor["T_peak"],
        motor["Kt_Nm_per_A"] * motor["I_peak_2min"],
        delivered / (w * w + motor["w_eps"] ** 2) ** 0.5,
    )


def patch_velocity(o, y):
    positions = o.contact_patch_positions_body_m
    v = y[14:17] + np.cross(y[17:20], positions) + o.contact_patch_tangents * o.jounce_speed_mps[:, None]
    a = np.cos(o.toe_rad)
    b = np.sin(o.toe_rad)
    return a * v[:, 0] + b * v[:, 1], a * v[:, 1] - b * v[:, 0]


def trial(scene, relaxed, fast=False, check=False, explicit=False):
    t0 = time.monotonic()
    model = create(41 if check else 33)
    model.slips = None
    v, duration = SCENES[scene]
    if v > 0:
        row, seed, y = solve_steady(model, v, 0.0)
        assert row["residual"] < 1e-7
        q, o = model.solve(y, 0, row["torque_Nm"])
        sx, sy = lengths(o.normal_loads_n, o.camber_rad)
        uv = np.r_[sx * o.slip_ratios, sy * np.tan(o.slip_angles_rad)]
        vx, vy = patch_velocity(o, y)
        assert np.max(abs(o.slip_ratios - (R * y[24:28] - vx) / np.maximum(abs(vx), 1.0))) < 1e-9
    else:
        y = model.initial_state(0.0)
        uv = np.zeros(8)
    z0 = np.r_[y, 0.0, uv if relaxed else []]

    def fun(t, z, export=False):
        y = z[:28]
        torque = z[28]
        gas, brake, hand = command(scene, t)
        if relaxed:
            model.slips = z[29:]
        brakes = coeff * brake * np.clip(y[24:28] / 0.1, -1.0, 1.0)
        q, o = model.solve(y, hand, torque * gr, brakes)
        rpm = 0.5 * gr * (y[26] + y[27])
        dz = np.empty_like(z)
        dz[:14] = o.derivative[:14]
        dz[14:28] = q
        dz[28] = (shaft_torque(rpm, gas) - torque) / ctrl["torque_time_s"]
        if relaxed:
            vx, vy = patch_velocity(o, y)
            ve = np.sqrt(vx**2 + 0.25)
            sx, sy = lengths(o.normal_loads_n, o.camber_rad)
            dz[29:33] = R * y[24:28] - vx - ve * z[29:33] / sx
            dz[33:] = -vy - ve * z[33:] / sy
        if export:
            rot = _body_to_world_rotation(y[3:6])
            local = y[14:17]
            row = dict(
                time_s=t,
                speed_mps=np.linalg.norm(local),
                yaw_rps=dz[5],
                s_m=y[0],
                y_m=y[1],
                beta_deg=np.degrees(np.arctan2(local[1], max(0.2, local[0]))),
                roll_deg=np.degrees(y[3]),
                pitch_deg=np.degrees(y[4]),
                heading_rad=y[5],
                gas=gas,
                brake=brake,
                hand_deg=hand,
                rpm=abs(rpm) * 30 / np.pi,
                torque_Nm=torque * gr,
                lat_g=(q[1] + np.cross(y[17:20], local)[1]) / G,
                acc_g=(q[0] + np.cross(y[17:20], local)[0]) / G,
            )
            for name, arr in [
                ("omega", y[24:28]),
                ("Fz_N", o.normal_loads_n),
                ("Fx_N", model.wrench[0]),
                ("Fy_N", model.wrench[1]),
                ("Mz_Nm", model.wrench[4]),
                ("kappa", model.mf_inputs[1]),
                ("alpha_deg", np.rad2deg(model.mf_inputs[0])),
                ("camber_deg", np.rad2deg(o.camber_rad)),
                ("jounce_mm", 1000 * o.jounce_m),
                ("heading_deg", np.rad2deg(o.toe_rad)),
            ]:
                row.update({s + "_" + name: f for s, f in zip(axles, arr)})
            return row
        return dz

    dt = 0.006
    span = np.minimum(duration, np.arange(0, duration + 1e-10, dt))
    tol = 1.0e-4 if fast else (5e-7 if check else 1.0e-5)

    def jac(t, z):
        # Inertial positions are cyclic, with zero Jacobian columns. Fixed perturbations
        # avoid unbounded differencing steps when starting from rest.
        base = fun(t, z)
        a = np.zeros((len(z), len(z)))
        for j in range(2, len(z)):
            if 10 <= j < 14:
                continue
            step = 1.0e-7 * max(1.0, abs(z[j]))
            q = z.copy()
            q[j] += step
            a[:, j] = (fun(t, q) - base) / step
        return a

    if v == 0 and relaxed:
        # Stationary transient states repeatedly cross zero. Avoid coupling the
        # adaptive solver to sign switches inside the residual aligning moment.
        from types import SimpleNamespace

        y = z0.copy()
        history = [y]
        n = 12 if check else 6
        h = dt / n
        for i, t in enumerate(span[:-1]):
            for j in range(n):
                u = t + j * h
                k1 = fun(u, y)
                k2 = fun(u + h / 2, y + k1 * h / 2)
                k3 = fun(u + h / 2, y + k2 * h / 2)
                k4 = fun(u + h, y + k3 * h)
                y = y + (h / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
            history.append(y)
            if i % 160 == 0:
                print("RK4", scene, "time", round(t + dt, 3), "v", round(y[14], 4), flush=True)
        sol = SimpleNamespace(t=span, y=np.asarray(history).T, nfev=4 * n * (len(span) - 1))
    else:
        extra = {"method": "DOP853"} if explicit else {"method": "BDF", "jac": jac if v == 0 else None}
        sol = solve_ivp(
            fun,
            (0, duration),
            z0,
            rtol=tol,
            atol=tol * 2e-4,
            **extra,
            max_step=0.006 if check else 0.015,
            t_eval=span,
        )
        assert sol.success, sol.message
    rows = [fun(t, y, True) for t, y in zip(sol.t, sol.y.T)]
    model.slips = None
    a = pd.DataFrame(rows)
    key = (
        scene
        + ("_transient" if relaxed else "_direct")
        + ("_fine" if check else "")
        + ("_rk" if explicit else "")
    )
    print(
        key,
        "steps",
        sol.nfev,
        "wall_s",
        round(time.monotonic() - t0, 1),
        "end m/s",
        round(a.speed_mps.iloc[-1], 4),
        "yaw peak",
        round(abs(a.yaw_rps).max(), 4),
        "peak k",
        round(abs(a.RL_kappa).max(), 3),
        "roll",
        round(abs(a.roll_deg).max(), 3),
        flush=True,
    )
    out = SRC / "maneuvers"
    out.mkdir(exist_ok=True)
    a.to_csv(out / (key + ".csv"), index=False, float_format="%.9g")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        parts = name.split(":")
        trial(parts[0], "direct" not in parts, "fast" in parts, "fine" in parts, "rk" in parts)
