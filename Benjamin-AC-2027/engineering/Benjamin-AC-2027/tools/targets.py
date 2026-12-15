"""Extract the Benjamin 2027 vehicle and generate independent AC scoring targets.
Run through BobSim.ps1. No simulator car files are read here."""

from dataclasses import asdict
from pathlib import Path
import os, sys, json, hashlib
import numpy as np
import pandas as pd

sys.path[:0] = ["/workspace", "/evaluator"]
from _0_Utils.vehicle_io import load_yaml, parse_tir, repo_root
from _0_Utils.dyn_py.parameters import (
    _mass_components,
    _combine_mass_properties,
    load_reduced_vehicle_parameters,
    project_powertrain_limits,
)
from _0_Utils.kin_py.kinematics import CornerKinematics
from tire import MF52Tire

ROOT = Path("/study")
SRC = ROOT / "inputs"
YAML = repo_root() / "2027.yml"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
PROOF = json.loads((SRC / "source.json").read_text())
TIR = repo_root() / "_0_Utils/tire_templates" / next(k for k in PROOF["sources"] if k.endswith(".tir"))
B = repo_root() / "_0_Utils/external/BobLib/BobLib"
DIFF = B / "Drivelines/Internal/Differential1D.mo"
SLIP = B / "Chassis/Suspension/Tires/MF52/SlipModel/TransientSlip.mo"
for f in [YAML, TIR, SLIP, Path("/evaluator/tire.py"), repo_root() / "_0_Utils/vehicle_io.py"]:
    assert sha(f) == PROOF["sources"][f.name], f
assert os.getenv("IMAGE_ID") == PROOF["image"]
d = load_yaml(YAML)
c = parse_tir(TIR)
from studies.frozen_2027.radius_skidpad import MU_SCALE

assert abs(PROOF["grip_factor"] - MU_SCALE) < 1e-15
assert PROOF["scaled_once"] == ["PDX1", "PDX2", "PDY1", "PDY2"]
for name in PROOF["scaled_once"]:
    c[name] *= PROOF["grip_factor"]
MF = MF52Tire(c)
params = json.loads((SRC / "road_parameters.json").read_text())
assert sha(SRC / "road_parameters.json") == PROOF["hashes"]["road_parameters.json"]
for name, v in MF.coefficients.items():
    assert v == params[name], name
R = c["UNLOADED_RADIUS"]


def dump(p, x):
    p.write_text(json.dumps(x, indent=2, sort_keys=True, allow_nan=False) + "\n")


def main():
    v = load_reduced_vehicle_parameters(YAML, kinematics_mode="nonlinear")
    bodies = _mass_components(d)
    m, cg, J = _combine_mass_properties(bodies)
    ms, cgs, Js = _combine_mass_properties([i for i in bodies if not i[0].endswith(".unsprung")])
    assert np.allclose(J, v.inertia)
    data = dict(
        name=d["vehicle"],
        setup=d["provenance"]["arb_setting"],
        inherited=d["provenance"]["unavailable_in_workbook_inherited_from_orion"],
        mass=m,
        cg=cg,
        I=J.tolist(),
        reduced_I=v.sprung_inertia.tolist(),
        sprung=ms,
        sprung_cg=cgs,
        sprung_I=Js.tolist(),
        Fz=v.static_wheel_loads_n,
        wb=v.wheelbase_m,
        front_fraction=1 + cg[0] / v.wheelbase_m,
        brakes=d["brake"],
        driveline=d["powertrain"],
        road_scale=PROOF["grip_factor"],
        limits=asdict(project_powertrain_limits(d, driven_wheel_radius_m=R)),
        tire={
            k: c[k]
            for k in "WIDTH UNLOADED_RADIUS RIM_RADIUS RIM_WIDTH VERTICAL_STIFFNESS IP FNOMIN FZMIN FZMAX".split()
        },
        aero_enabled=False,
    )
    src = [
        YAML,
        TIR,
        SLIP,
        DIFF,
        repo_root() / "_0_Utils/dyn_py/parameters.py",
        repo_root() / "_0_Utils/dyn_py/models.py",
        repo_root() / "_0_Utils/kin_py/kinematics.py",
        repo_root() / "_0_Utils/vehicle_io.py",
        Path("/evaluator/tire.py"),
    ]
    # Terms omitted in the YAML come from BobLib's controller and brake defaults.
    books = [
        "Controllers/VCU.mo",
        "Controllers/Internal/VCUCore.mo",
        "ElectricDrives/Internal/PowerLimitedMotor.mo",
        "PowerElectronics/Internal/InverterDCCore.mo",
        "Records/VehicleRecord/Controllers/VCURecord.mo",
        "Chassis/Brakes/BasicVCUBrakes.mo",
        "Experiments/Standards/Templates/Vehicle/BaseVehicleSim.mo",
    ]
    src.extend(B / s for s in books)
    src.extend(
        [
            repo_root() / "_0_Utils/kin_py/rack_lookup.py",
            repo_root() / "studies/frozen_2027/radius_skidpad.py",
        ]
    )
    import re

    record = (B / books[4]).read_text()
    engine = (B / books[2]).read_text()
    max_combined = float(re.search(r"mechanicalBrakeTorqueLimit\s*=\s*([.\d]+)", record).group(1))
    actuator = float(re.search(r"tau_tau\s*=\s*([.\d]+)", engine).group(1))
    loss = re.search(r"lossTable\[:,\s*2\]\s*=\s*\[([^]]+)\]", engine).group(1)
    table = [[float(v.strip()) for v in row.split(",")] for row in loss.split(";")]
    data["controller_defaults"] = dict(
        combined_brake_Nm=max_combined, torque_time_s=actuator, loss_rpm_W=table
    )
    data["digest"] = {i.as_posix(): sha(i) for i in src}
    rows = []
    for i, name in enumerate(("front", "rear")):
        q = d[name]
        h = q["suspension"]
        data[name] = dict(
            pickups=h,
            steer=q["steering"],
            unsprung=q["masses"]["unsprung"],
            toe_deg=q["wheel"]["toe_deg"],
            camber_deg=q["wheel"]["camber_deg"],
            spin=v.wheel_inertia_kg_m2[2 * i],
            track=2 * h["wheel_center_m"][1],
            K=v.suspension_stiffness_n_per_m[2 * i],
            C=v.suspension_damping_n_s_per_m[2 * i],
            Kbar=v.antiroll_stiffness_nm_per_rad[i],
            Ct=v.tire_vertical_damping_n_s_per_m[2 * i],
            effective=d["effective_suspension"][name],
        )
        link = CornerKinematics.from_vehicle(d, name)
        for j in [-25, -15, -10, -5, 0, 5, 10, 15, 25]:
            for ha in (
                [-120, -90, -60, -40, -25, -12, -6, -4, -1, 0, 1, 4, 6, 12, 25, 40, 60, 90, 120]
                if not i
                else [0]
            ):
                rack = ha / 360 * q["steering"]["rack_travel_per_rev_m"]
                _, x, e = link.solve_jounce(j / 1000, np.zeros(3), rack)
                assert e < 1.0e-8
                ahead = (x.tire_front - x.wheel_center) / np.linalg.norm(x.tire_front - x.wheel_center)
                rows.append(
                    [
                        name,
                        j,
                        ha,
                        rack * 1000,
                        np.degrees(np.arctan2(ahead[1], ahead[0])),
                        *x.wheel_center,
                        *x.lower_o,
                        *x.upper_o,
                        *x.tie_o,
                        *x.contact_patch,
                        *ahead,
                    ]
                )
    dump(SRC / "vehicle.json", data)
    fields = ["axle", "jounce_mm", "handwheel_deg", "rack_mm", "toe_deg"] + [
        f"{label}_{axis}"
        for label in ("hub", "lower", "upper", "tie", "patch", "direction")
        for axis in "xyz"
    ]
    pd.DataFrame(rows, columns=fields).to_csv(SRC / "linkage.csv", index=False, float_format="%.12g")
    grid = []
    for fz in (222, 300, 445, 650, 667, 890, 1000, 1112):
        for g in (0.0, 2.0, 4.0):
            for a in np.arange(-12, 12.01, 0.25):
                grid.append([fz, g, a, 0.0])
            for k in np.arange(-70, 51) * 0.005:
                if abs(k) > 1e-8:
                    grid.append([fz, g, 0.0, k])
            for a in [-12.0, -6.0, -3.0, 3.0, 6.0, 12.0]:
                for k in [-0.15, -0.1, -0.05, 0.05, 0.1, 0.15]:
                    grid.append([fz, g, a, k])
    table = pd.DataFrame(grid, columns=["N", "gamma_deg", "alpha_deg", "kappa"])
    table[["Fx", "Fy", "Mx", "My", "Mz"]] = np.array(
        MF.evaluate(table.N, np.deg2rad(table.alpha_deg), table.kappa, np.deg2rad(table.gamma_deg), 10.0)
    ).T
    table["evaluation_load"] = table.N.isin([300, 650, 1000])
    table.to_csv(SRC / "r20.csv", index=False, float_format="%.12g")
    # Independent Sobol sample, plus the negative-inclination extension, load fade and endpoints.
    from scipy.stats import qmc

    u = qmc.Sobol(5, seed=27075, scramble=True).random_base2(14)
    lo = np.array([c[key] for key in ["FZMIN", "ALPMIN", "KPUMIN", "CAMMIN"]] + [3.0])
    hi = np.array([c[key] for key in ["FZMAX", "ALPMAX", "KPUMAX", "CAMMAX"]] + [42.0])
    pts = lo + u * (hi - lo)
    neg = pts[:4096].copy()
    neg[:, 3] *= -1
    import itertools

    edge = np.array(
        list(
            itertools.product(
                [0, 0.0001, 0.1, 15, 115, 196.9, 197, 667, 1207, 1420],
                [lo[1], 0, hi[1]],
                [lo[2], 0, hi[2]],
                [lo[3], hi[3]],
                [0.5, 38.0],
            )
        )
    )
    matrix = np.vstack([pts, neg, edge])
    pred = np.array(MF.evaluate(*matrix.T)).T
    np.savez_compressed(
        SRC / "r20_check.npz", inputs=matrix, outputs=pred, n_inside=len(pts), n_negative=len(neg)
    )
    print("2027", m, cg, "R20 rows", len(table), "+", len(matrix), "linkage rows", len(rows))


if __name__ == "__main__":
    main()
