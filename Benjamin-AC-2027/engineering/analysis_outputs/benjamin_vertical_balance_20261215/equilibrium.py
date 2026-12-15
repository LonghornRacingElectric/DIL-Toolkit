"""Independent equilibrium checks using the pinned model, without integrating or tuning the car."""

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
import reference as r
from physics import OUT, BASE, V, M, MS, W, g, wheels, offset, monitor, record


class NoTraction(r.VehicleModel14DOF):
    """Test only the suspension and vertical force equations, with the road applying no shear."""

    def _tire_forces(self, normal_loads, *args):
        return np.zeros(4), np.zeros(4)


def static(p):
    car = NoTraction(p)

    def at(x):
        y = car.initial_state()
        y[2:5] = x[:3]
        y[6:10] = x[3:]
        o = car.evaluate(y, r.ModelInputs(rack_displacement_m=0, road_relative_camber=True))
        return y, o

    def f(x):
        _, o = at(x)
        return o.generalized_acceleration[[2, 3, 4, 6, 7, 8, 9]]

    sol = least_squares(f, np.zeros(7), x_scale="jac", xtol=1.0e-13, ftol=1.0e-13, gtol=1.0e-13)
    assert np.max(abs(sol.fun)) < 1.0e-8
    ans = []
    for tag, a in [("nominal", np.zeros(7)), ("settled", sol.x)]:
        y, o = at(a)
        n = o.normal_loads_n
        R = r._body_to_world_rotation(y[3:6])
        x = (o.contact_patch_positions_body_m @ R.T)[:, 0]
        mu = np.array(p.unsprung_mass_kg)
        # Reconstruct the actual loaded CG assuming hub mass follows the wheel centre.
        xhub = (
            (p.corner_positions[:, 0] + o.wheel_center_offsets_m[:, 0]) * R[0, 0]
            + (p.corner_positions[:, 1] + o.wheel_center_offsets_m[:, 1]) * R[0, 1]
            + (
                p.corner_positions[:, 2]
                + r.d["front"]["wheel"]["radius_m"]
                + o.wheel_center_offsets_m[:, 2]
            )
            * R[0, 2]
        )
        xcg = (MS * (R @ offset)[0] + mu @ xhub) / M
        rear_target = W * (np.mean(x[:2]) - xcg) / (np.mean(x[:2]) - np.mean(x[2:]))
        ans.append(
            dict(
                state=tag,
                normal_N=sum(n),
                front_N=sum(n[:2]),
                rear_N=sum(n[2:]),
                specified_rear_N=W * (1 - V["front_fraction"]),
                rear_from_pose_N=rear_target,
                body_pitch_deg=np.rad2deg(y[4]),
                pitch_moment_Nm=o.body_moment_nm[1],
                residual_overall_pitch_Nm=-np.dot(x - xcg, n),
                pitch_accel_rad_s2=o.generalized_acceleration[4],
                expected_gravity_moment_Nm=MS * g * offset[0],
                rear_shift_expected_N=-MS * g * offset[0] / V["wb"],
                max_tire_shear_N=abs(o.wheel_forces_body_n[:, :2]).max(),
            )
        )
    d = pd.DataFrame(ans)
    d.to_csv(OUT / "static_test.csv", index=False, float_format="%.13g")
    print(d.to_string(index=False))
    assert abs(d.pitch_moment_Nm.iloc[0] + MS * g * offset[0]) < 0.1


def reconstitute(m, t):
    # Reconstruct the archived state, then re-solve the original equations with that seed.
    p = m.parameters
    f = np.array([t[w + "_Fz_N"] for w in wheels])
    u = (np.array(p.static_wheel_loads_n) - f) / np.array(p.tire_vertical_stiffness_n_per_m)
    j = np.array([t[w + "_jounce_mm"] for w in wheels]) / 1000
    ang = np.deg2rad([t.roll_deg, t.pitch_deg, 0])
    rot = r._body_to_world_rotation(ang)
    height = u - j - (p.corner_positions @ rot[2] - p.corner_positions[:, 2])
    assert np.ptp(height) < 1.0e-7
    seed = np.r_[
        np.deg2rad(t.beta_deg),
        t.yaw_rps,
        t.torque_Nm,
        height.mean(),
        ang[:2],
        u,
        [t[w + "_omega"] for w in wheels],
    ]
    row, _, y = r.solve_steady(m, t.speed_mps, t.hand_deg, seed=seed)
    assert row["residual"] < 1.0e-6
    q, o = m.solve(y, t.hand_deg, row["torque_Nm"])
    assert abs(f - m.mfload).max() < 0.002
    a = record(m, y, q, o)
    # Reevaluate the bare vertical assembly without differential or aligning-moment wrappers.
    bare = r.VehicleModel14DOF(p)
    # The base model can have a different tire law. Give it the same tire forces for an identity check.
    bare._tire_forces = m._tire_forces
    bare_model = bare.evaluate(
        y, r.ModelInputs(rack_displacement_m=t.hand_deg * r.S, road_relative_camber=True)
    )
    assert abs(q[:3] - bare_model.generalized_acceleration[:3]).max() < 1.0e-8
    assert abs(q[6:10] - bare_model.generalized_acceleration[6:10]).max() < 1.0e-8
    geom = rot @ o.contact_patch_positions_body_m.T
    px, py, pz = geom
    # Diagnostic only. The reduced patch locations need not be coplanar.
    return {
        **a,
        "v": t.speed_mps,
        "h": t.hand_deg,
        "side": t.side,
        "yaw_rps": row["yaw_rps"],
        "lat_g": row["lat_g"],
        "residual": row["residual"],
        "roll_over_g": row["roll_deg"] / row["lat_g"],
        "archive_max_change_N": abs(o.normal_loads_n - f).max(),
        "world_patch_height_span_mm": np.ptp(pz) * 1000,
        **{w + "_patch_x": px[i] for i, w in enumerate(wheels)},
        **{w + "_patch_y": py[i] for i, w in enumerate(wheels)},
    }


def steady():
    m = monitor()
    static(m.parameters)
    d = pd.read_csv(BASE / "results/steady.csv")
    b = d[d.model == "BobSim"]
    assert len(b) == 144
    rows = [reconstitute(m, t) for _, t in b.iterrows()]
    f = pd.DataFrame(rows)
    f.to_csv(OUT / "bob_steady.csv", index=False, float_format="%.13g")
    print(
        f[
            [
                "normal_N",
                "dPz_N",
                "ref_error_N",
                "world_vector_z_N",
                "residual",
                "archive_max_change_N",
                "world_patch_height_span_mm",
            ]
        ]
        .agg(["min", "max"])
        .to_string()
    )
    assert abs(f.dPz_N).max() < 0.01
    assert (
        np.max(
            abs(
                f.ref_error_N + f.projected_lateral_N + f.projected_longitudinal_N + f.normal_projection_N
            )
        )
        < 1e-6
    )
    assert (f.normal_N == f.mf_sum_N).all()


if __name__ == "__main__":
    steady()
