"""Dry 75 m acceleration with a lane-following steering law in the reference.
Runs independently of AC. Driver offset and heading are measured from the initial pose.
"""

from maneuvers import *
from maneuvers import _body_to_world_rotation


def pilot(speed, y, yaw):
    look = max(4.0, 0.42 * speed)
    hand = -2 * 1.5494 * 4.22694 * np.degrees(y / look + np.sin(yaw)) / look
    return float(np.clip(hand, -15, 15))


def trial_lane(scene, guided=True, fine=False):
    v, duration = SCENES[scene]
    assert v == 0
    model = create(41 if fine else 33)
    model.slips = None
    initial = np.r_[model.initial_state(0.0), 0.0, np.zeros(8), 0.0]

    # Last state is the handwheel angle, with a 65 ms first-order response.
    def fun(t, z, export=False):
        y = z[:28]
        torque = z[28]
        gas, brake, raw = command(scene, t)
        assert brake == 0 and raw == 0
        speed = np.linalg.norm(y[14:17])
        demand = pilot(speed, y[1], y[5]) if guided else 0.0
        model.slips = z[29:37]
        q, o = model.solve(y, z[-1], torque * gr)
        rpm = 0.5 * gr * (y[26] + y[27])
        dz = np.empty_like(z)
        dz[:14] = o.derivative[:14]
        dz[14:28] = q
        dz[28] = (shaft_torque(rpm, gas) - torque) / ctrl["torque_time_s"]
        vx, vy = patch_velocity(o, y)
        ve = np.sqrt(vx**2 + 0.25)
        sx, sy = lengths(o.normal_loads_n, o.camber_rad)
        dz[29:33] = R * y[24:28] - vx - ve * z[29:33] / sx
        dz[33:37] = -vy - ve * z[33:37] / sy
        dz[37] = (demand - z[37]) / 0.065
        if not export:
            return dz
        local = y[14:17]
        row = dict(
            time_s=t,
            speed_mps=speed,
            yaw_rps=dz[5],
            s_m=y[0],
            y_m=y[1],
            beta_deg=np.degrees(np.arctan2(local[1], max(0.2, local[0]))),
            roll_deg=np.degrees(y[3]),
            pitch_deg=np.degrees(y[4]),
            heading_rad=y[5],
            hand_deg=z[37],
            gas=gas,
            brake=brake,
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

    step = 0.006
    repeats = 12 if fine else 6
    h = step / repeats
    y = initial
    times = np.arange(0, duration + 1e-10, step)
    rows = []
    for i, t in enumerate(times):
        rows.append(fun(t, y, True))
        if i == len(times) - 1:
            break
        for j in range(repeats):
            u = t + j * h
            k1 = fun(u, y)
            k2 = fun(u + h / 2, y + k1 * h / 2)
            k3 = fun(u + h / 2, y + k2 * h / 2)
            k4 = fun(u + h, y + k3 * h)
            y = y + (h / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
    model.slips = None
    a = pd.DataFrame(rows)
    print(
        scene,
        "guided",
        guided,
        "fine",
        fine,
        "75 m",
        np.interp(75, a.s_m, a.time_s),
        "lateral",
        np.interp(75, a.s_m, a.y_m),
        "peak hand",
        a.hand_deg.abs().max(),
        flush=True,
    )
    root = SRC / "maneuvers"
    if not guided:
        old = pd.read_csv(root / (scene + "_transient.csv"))
        assert old.shape == a.shape
        assert np.allclose(old[a.columns].values, a.values, rtol=2e-8, atol=1e-7)
        print(
            "Verified open-loop integration against the frozen full trace", flush=True
        )
    else:
        a.to_csv(
            root
            / ("lane_" + scene + "_transient" + ("_fine" if fine else "") + ".csv"),
            index=False,
            float_format="%.9g",
        )


if __name__ == "__main__":
    for name in sys.argv[1:] or ["accel:check", "accel", "fast", "accel:fine"]:
        trial_lane(name.split(":")[0], ":check" not in name, ":fine" in name)
