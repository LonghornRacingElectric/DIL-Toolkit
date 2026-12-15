"""Direct BobSim reference. SI, x forward, y left, z up. No AC calls or AC data."""

from targets import *
from _0_Utils.dyn_py.models import ModelInputs, VehicleModel14DOF, _body_to_world_rotation
from _0_Utils.kin_py.rack_lookup import RackKinematicLookup
from dataclasses import replace
from scipy.optimize import least_squares
from functools import lru_cache
from math import tanh, exp

VEH = json.loads((SRC / "vehicle.json").read_text())
for path, expected in VEH["digest"].items():
    assert sha(path) == expected, path
G = 9.80665
axles = ["FL", "FR", "RL", "RR"]
drive = d["powertrain"]["pDriveline"]
motor = d["powertrain"]["pMotor"]
gr = drive["finalDriveRatio"]
Jmot = (motor["rotorJ"] + drive["diffInputRotorJ"]) * gr**2
K = c["VERTICAL_STIFFNESS"]
S = d["front"]["steering"]["rack_travel_per_rev_m"] / 360


def lock_force(dw, torque):
    ramp = (
        drive["diff_lockFractionAccel"]
        if torque * drive["diff_driveSideTorqueSign"] >= 0
        else drive["diff_lockFractionDecel"]
    )
    cap = min(drive["diff_T_capacity_max"], drive["diff_T_preload"] + 0.5 * ramp * abs(torque))
    k = drive["diff_kineticFrictionRatio"]
    z = dw / drive["diff_w_transition"]
    return min(cap, max(-cap, cap * (k + (1 - k) * exp(-z * z)) * tanh(-z) - drive["diff_c_viscous"] * dw))


def lengths(normal, gamma):
    nominal = c["FNOMIN"]
    f = np.maximum(0.001, normal)
    d = f / (nominal * c["LFZO"]) - 1
    sx = f * (c["PTX1"] + c["PTX2"] * d) * np.exp(-c["PTX3"] * d) * R / nominal * c["LSGKP"]
    sy = (
        c["PTY1"]
        * np.sin(2 * np.arctan(f / (c["PTY2"] * nominal * c["LFZO"])))
        * (1 - c["PKY3"] * abs(gamma))
        * R
        * c["LFZO"]
        * c["LSGAL"]
    )
    return np.maximum(sx, 0.0001), np.maximum(sy, 0.0001)


class Reference(VehicleModel14DOF):
    # MF is parameterized by inclination measured as the height of the +left spin axis.
    slips = None

    def _tire_forces(self, normal_loads, slip_angles, slip_ratios, camber_rad, inputs):
        if self.slips is not None:
            sx, sy = lengths(normal_loads, camber_rad)
            slip_angles = np.clip(np.arctan2(self.slips[4:], sy), -1.2, 1.2)
            slip_ratios = np.clip(self.slips[:4] / sx, -2.0, 2.0)
        self.mf_inputs = slip_angles, slip_ratios
        self.wrench = MF.evaluate(normal_loads, slip_angles, slip_ratios, -camber_rad, self.u)
        return self.wrench[:2]

    def solve(self, state, hand, t, brakes=(0.0, 0.0, 0.0, 0.0), bare=False):
        self.u = state[14]
        b1, b2, b3, b4 = brakes
        o = self.evaluate(
            state,
            ModelInputs(
                road_relative_camber=True,
                rack_displacement_m=hand * S,
                wheel_torques_nm=(-b1, -b2, 0.5 * t - b3, 0.5 * t - b4),
            ),
        )
        q = o.generalized_acceleration.copy()
        p = self.parameters
        if not bare:
            # Model14DOF accepts wheel torques. Add the two halfshafts, motor and input rotor
            # as rigid inertias, and the BobLib Differential1D clutch law.
            j = p.wheel_inertia_kg_m2[2]
            rear = j + drive["halfshaftLeftJEquivalent"]
            mean = j * (q[12] + q[13]) / (2 * rear + Jmot)
            delta = state[26] - state[27]
            lock = lock_force(delta, t - Jmot * mean)
            diff = (0.5 * j * (q[12] - q[13]) + lock) / rear
            q[12:14] = mean + diff, mean - diff
            # The reduced model uses forces only. Apply the R20 aligning moment once, about road normal.
            mz = sum(self.wrench[4])
            rot = _body_to_world_rotation(state[3:6])
            q[3:6] += np.linalg.solve(p.sprung_inertia, rot[2, :] * mz)
        return q, o


@lru_cache(maxsize=4)
def create(samples=33):
    p = load_reduced_vehicle_parameters(YAML, kinematics_mode="nonlinear")
    kin = (
        RackKinematicLookup(d, travel_limit_m=0.055, rack_limit_m=0.031, sample_count=samples)
        if samples
        else p.kinematics
    )
    p = replace(
        p,
        kinematics=kin,
        cl_area_m2=0.0,
        cd_area_m2=0.0,
        wheel_radius_m=(R,) * 4,
        tire_vertical_stiffness_n_per_m=(K,) * 4,
    )
    return Reference(p)


def solve_steady(m, v, hand, r=None, seed=None, bare=False):
    """Equilibrium at known handwheel and speed or known yaw rate and speed."""
    p = m.parameters
    yaw = hand * np.pi / 180 * v / (4.22694 * p.wheelbase_m) if r is None else r
    ay = yaw * v / G
    load = np.array([1, -1, 1, -1]) * ay
    if seed is None:
        seed = np.r_[
            yaw * p.corner_positions[0, 0] / v - 0.046 * ay,
            yaw if r is None else hand,
            4 + 13 * ay**2,
            0.0,
            0.019 * ay,
            0.0,
            load * 0.0022,
            (v - yaw * p.corner_positions[:, 1]) / R,
        ]

    def evaluate(x):
        beta = x[0]
        h, rate = (hand, x[1]) if r is None else (x[1], r)
        y = m.initial_state(v)
        y[2:5] = x[3:6]
        y[6:10] = x[6:10]
        rotation = _body_to_world_rotation(y[3:6])
        y[14:17] = rotation.T @ [v * np.cos(beta), v * np.sin(beta), 0]
        y[17:20] = rotation.T @ [0, 0, rate]
        y[24:28] = x[10:14]
        q, o = m.solve(y, h, x[2], bare=bare)
        return np.r_[q[:3] / G, q[3:6] / 10, q[6:10] / 40, q[10:14] / 2500], y, o, h, rate

    b = np.r_[
        0.29, 4.0 if r is None else 122.0, 600.0, 0.012, 0.045, 0.018, np.full(4, 0.012), np.full(4, 240.0)
    ]
    sol = least_squares(
        lambda z: evaluate(z)[0],
        np.clip(seed, -b + 0.000001, b - 0.000001),
        bounds=(-b, b),
        max_nfev=70,
        x_scale="jac",
        gtol=1e-10,
        ftol=1e-10,
        xtol=1e-10,
    )
    res, y, o, h, rate = evaluate(sol.x)
    row = dict(
        speed_mps=v,
        hand_deg=h,
        yaw_rps=rate,
        radius_m=v / abs(rate) if abs(rate) > 1e-6 else 1e7,
        lat_g=rate * v / G,
        beta_deg=np.degrees(sol.x[0]),
        roll_deg=np.degrees(y[3]),
        pitch_deg=np.degrees(y[4]),
        torque_Nm=sol.x[2],
        rack_mm=h * S * 1000,
        residual=abs(res).max(),
        nfev=sol.nfev,
        base=bare,
    )
    fx, fy, _, _, mz = MF.evaluate(o.normal_loads_n, o.slip_angles_rad, o.slip_ratios, -o.camber_rad, v)
    for k, vals in [
        ("Fz_N", o.normal_loads_n),
        ("Fx_N", fx),
        ("Fy_N", fy),
        ("Mz_Nm", mz),
        ("jounce_mm", o.jounce_m * 1000),
        ("alpha_deg", np.degrees(o.slip_angles_rad)),
        ("camber_deg", np.degrees(o.camber_rad)),
        ("kappa", o.slip_ratios),
        ("omega", y[24:28]),
        ("heading_deg", np.degrees(o.toe_rad)),
    ]:
        for a, f in zip(axles, vals):
            row[a + "_" + k] = f
    return row, sol.x, y
