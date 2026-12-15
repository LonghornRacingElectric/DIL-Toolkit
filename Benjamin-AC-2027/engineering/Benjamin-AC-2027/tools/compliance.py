"""Small-signal vertical response of the 2027 chassis on level ground.

The stationary test restrains translation in X and Y and omits planar rolling forces.
Apply known force and torque pulses to the body in both solvers; no fitted gains.
"""

from reference import *
from scipy.integrate import solve_ivp


def pulse(t, t0, width):
    u = (t - t0) / width
    return np.sin(np.pi * u) ** 2 if 0.0 < u < 1.0 else 0.0


def main():
    model = create(33)

    # A stationary contact has no test-belt conicity shift in this experiment.
    def unloaded(*args, **kw):
        return np.zeros(4), np.zeros(4)

    model._tire_forces = unloaded
    y0 = model.initial_state(0.0)
    p = model.parameters

    def rhs(t, y, collect=False):
        F = -350 * pulse(t, 0.21, 0.24)
        M = 170 * pulse(t, 1.68, 0.21)
        P = 240 * pulse(t, 3.21, 0.30)
        o = model.evaluate(y, ModelInputs(road_relative_camber=True, rack_displacement_m=0.0))
        v = o.derivative.copy()
        v[14:16] = 0
        v[16] += F / p.sprung_mass_kg
        v[17:20] += np.linalg.solve(p.sprung_inertia, [M, P, 0.0])
        if collect:
            row = dict(
                time_s=t,
                force_N=F,
                roll_command_Nm=M,
                pitch_command_Nm=P,
                heave_mm=y[2] * 1000,
                roll_deg=np.degrees(y[3]),
                pitch_deg=np.degrees(y[4]),
            )
            for a, f, j in zip(axles, o.normal_loads_n, o.jounce_m):
                row[a + "_Fz_N"] = f
                row[a + "_jounce_mm"] = 1000 * j
            return row
        return v

    t = np.arange(-700, 1700) * 0.003
    solution = solve_ivp(
        rhs, (t[0], t[-1]), y0, method="BDF", t_eval=t, max_step=0.004, rtol=3e-6, atol=1e-9
    )
    assert solution.success
    out = pd.DataFrame([rhs(t, y, True) for t, y in zip(t, solution.y.T)])
    out.iloc[:701].to_csv(SRC / "settle.csv", index=False, float_format="%.11g")
    out = out.iloc[700:].reset_index(drop=True)
    out.to_csv(SRC / "compliance.csv", index=False, float_format="%.11g")
    print(
        "heave, roll, pitch peak magnitudes",
        out[["heave_mm", "roll_deg", "pitch_deg"]].abs().max().to_numpy(),
    )


if __name__ == "__main__":
    main()
