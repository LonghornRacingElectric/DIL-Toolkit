"""Do the launch offsets survive smaller time steps? Run with BobSim.ps1 -Study refinement.

No car files or AC measurements enter the equations. Keep the target trajectories frozen.
"""

import concurrent.futures
from lane import pilot
from maneuvers import (
    SCENES,
    command,
    create,
    shaft_torque,
    patch_velocity,
    lengths,
    gr,
    ctrl,
    R,
    SRC,
    np,
    pd,
    sha,
    dump,
    Path,
    os,
)


def sample(args):
    scene, steered, mesh, n = args
    assert SCENES[scene][0] == 0
    model = create(mesh)
    model.slips = None
    z = np.r_[model.initial_state(0.0), 0.0, np.zeros(8), 0.0]
    step = 0.006 / n

    def rhs(t, z):
        y = z[:28]
        torque = z[28]
        gas, brake, hand = command(scene, t)
        assert brake == 0 and hand == 0
        demand = pilot(np.linalg.norm(y[14:17]), y[1], y[5]) if steered else 0.0
        model.slips = z[29:37]
        q, obs = model.solve(y, z[-1], torque * gr)
        om = 0.5 * gr * (y[26] + y[27])
        dz = np.empty_like(z)
        dz[:14] = obs.derivative[:14]
        dz[14:28] = q
        dz[28] = (shaft_torque(om, gas) - torque) / ctrl["torque_time_s"]
        vx, vy = patch_velocity(obs, y)
        ve = np.sqrt(vx**2 + 0.25)
        sx, sy = lengths(obs.normal_loads_n, obs.camber_rad)
        dz[29:33] = R * y[24:28] - vx - ve * z[29:33] / sx
        dz[33:37] = -vy - ve * z[33:37] / sy
        dz[37] = (demand - z[37]) / 0.065
        return dz

    span = np.arange(0, SCENES[scene][1] + 1e-10, 0.006)
    log = []
    for k, t in enumerate(span):
        g = rhs(t, z)
        log.append(
            [
                t,
                z[0],
                z[1],
                np.linalg.norm(z[14:17]),
                z[5],
                g[5],
                z[-1],
                *model.mf_inputs[1],
            ]
        )
        if k == len(span) - 1:
            break
        for j in range(n):
            u = t + j * step
            a = g if j == 0 else rhs(u, z)
            b = rhs(u + step / 2, z + step * a / 2)
            c = rhs(u + step / 2, z + step * b / 2)
            d = rhs(u + step, z + step * c)
            z = z + (step / 6) * (a + 2 * b + 2 * c + d)
    model.slips = None
    name = ("lane_" if steered else "") + scene
    table = pd.DataFrame(
        log,
        columns=[
            "time_s",
            "s_m",
            "y_m",
            "speed_mps",
            "heading_rad",
            "yaw_rps",
            "hand_deg",
            "FL_kappa",
            "FR_kappa",
            "RL_kappa",
            "RR_kappa",
        ],
    )
    assert np.isfinite(table.to_numpy()).all()
    if (mesh, n) == (33, 6) or ((mesh, n) == (41, 12) and scene == "accel"):
        baseline = pd.read_csv(
            SRC
            / "maneuvers"
            / (name + "_transient" + ("_fine" if n == 12 else "") + ".csv")
        )
        assert np.allclose(
            table.to_numpy(), baseline[table.columns].to_numpy(), rtol=2e-8, atol=1e-7
        )

    def at75(field):
        if table.s_m.max() >= 75:
            assert (np.diff(table.s_m)[10:] > 0).all()
            return np.interp(75, table.s_m, table[field])
        return None

    peak = table[["RL_kappa", "RR_kappa"]].to_numpy().max()
    record = dict(
        scene=name,
        mesh=mesh,
        step_ms=6 / n,
        time_75_s=at75("time_s"),
        offset_75_m=at75("y_m"),
        hand_75_deg=at75("hand_deg"),
        peak_rear_kappa=peak,
        exceeds_p25=peak > 0.25,
        speed_end_mps=table.speed_mps.iloc[-1],
        yaw_end_rps=table.yaw_rps.iloc[-1],
    )
    print(
        scene,
        steered,
        mesh,
        n,
        "offset",
        record["offset_75_m"],
        "peak",
        round(peak, 6),
        flush=True,
    )
    return record, table


def main():
    tests = [("accel", False, m, n) for m in (33, 41) for n in (6, 12, 24)]
    tests += [("accel", True, 33, 6), ("accel", True, 41, 12), ("accel", True, 41, 24)]
    tests += [("accel", False, 41, 48), ("accel", False, 49, 24)]
    tests += [
        ("edge" + str(i), False, 41, n) for n in (12, 24) for i in (715, 720, 725, 730)
    ]
    tests.sort(key=lambda t: -SCENES[t[0]][1] * t[-1])
    out = SRC / "refinement"
    out.mkdir(exist_ok=True)
    rows = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(sample, t) for t in tests]
        for job in concurrent.futures.as_completed(jobs):
            row, df = job.result()
            rows.append(row)
            m = int(round(1000 * row["step_ms"]))
            df.to_csv(
                out / (f"{row['scene']}_{row['mesh']}_{m}us.csv"),
                index=False,
                float_format="%.11g",
            )
    d = pd.DataFrame(rows).sort_values(
        ["scene", "mesh", "step_ms"], ascending=[True, True, False]
    )
    d.to_csv(out / "summary.csv", index=False, float_format="%.11g")
    dump(
        out / "method.json",
        dict(
            image=os.getenv("IMAGE_ID"),
            solver="RK4",
            sample_s=0.006,
            files={
                name: sha(Path(__file__).with_name(name))
                for name in [
                    "reference.py",
                    "scenes.py",
                    "maneuvers.py",
                    "lane.py",
                    "refinement.py",
                ]
            },
        ),
    )
    print(d.to_string(index=False))


if __name__ == "__main__":
    main()
