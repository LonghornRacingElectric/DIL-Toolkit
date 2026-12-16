"""Audit physical inputs by reading the actual release tree back from disk."""

import configparser, sys, wave, re, struct
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import *
from score import ac, folder


def read(section):
    p = configparser.RawConfigParser()
    p.read(CAR / "data" / (section + ".ini"), encoding="utf8")
    return p


def vector(s):
    return np.array(list(map(float, s.split(","))))


def main(tag):
    car, link = read("car"), read("suspensions")
    t = read("tyres")
    body, base = car["BASIC"], link["BASIC"]
    kg = float(body["TOTALMASS"])
    mass = kg + 0.75 * float(car["FUEL"]["FUEL"])
    whl = vector(body["INERTIA"])
    bw, bh, bl = whl
    j = np.array([bw * bw + bh * bh, bl * bl + bh * bh, bw * bw + bl * bl]) * kg / 12
    wb = float(base["WHEELBASE"])
    front, back = link["FRONT"], link["REAR"]
    hubs = np.repeat([float(c["HUB_MASS"]) for c in (front, back)], 2)
    sprung = mass - hubs.sum()
    front_factor = float(base["CG_LOCATION"])
    weight = (sprung * front_factor + hubs[:2].sum()) / mass
    rows = []

    def metric(label, ref, build, tol):
        ref = float(ref)
        build = float(build)
        rows.append(
            dict(
                metric=label,
                target=ref,
                assembled=build,
                difference=build - ref,
                absolute_tolerance=tol,
            )
        )
        assert abs(ref - build) < tol, rows[-1]

    metric("mass_kg", V["mass"], mass, 1.0e-7)
    metric("wheelbase_m", V["wb"], wb, 1.0e-8)
    metric("sprung_kg", V["sprung"], sprung, 1e-7)
    metric("front_fraction", V["front_fraction"], weight, 1.0e-7)
    h = -vector(body["GRAPHICS_OFFSET"])[1]
    metric("sprung_height_m", H, h, 1.0e-8)
    for name, x, y in zip(["roll", "pitch", "yaw"], np.diag(V["sprung_I"]), j):
        metric("sprung_" + name + "_kg_m2", x, y, 1.0e-6)
    points = []
    for i, (name, c) in enumerate([("front", front), ("rear", back)]):
        ax = V[name]
        tire = t[name.upper()]
        track = float(c["TRACK"])
        hard = {**ax["pickups"], **ax["steer"]}
        metric(name + "_track_m", ax["track"], track, 1.0e-8)
        for field, ac_key in [
            ("K", "SPRING_RATE"),
            ("C", "DAMP_BUMP"),
            ("C", "DAMP_REBOUND"),
        ]:
            metric(name + "_" + ac_key, ax[field], c[ac_key], 1.0e-7)
        metric(
            name + "_bar_Nm_rad",
            ax["Kbar"],
            float(link["ARB"][name]) * track**2,
            1.0e-5,
        )
        metric(name + "_hub_kg", ax["unsprung"]["mass_kg"], c["HUB_MASS"], 1.0e-8)
        for field, ref in [
            ("RATE", K),
            ("DAMP", ax["Ct"]),
            ("PRESSURE_STATIC", 12.0),
            ("RADIUS", R),
            ("WIDTH", V["tire"]["WIDTH"]),
        ]:
            metric(name + "_tire_" + field, ref, tire[field], 1.0e-7)
        # Native AC input is inward, up, forward. Transform it back to the BobSim design pose.
        for point, key in [
            ("upper_fore_i_m", "WBCAR_TOP_FRONT"),
            ("upper_aft_i_m", "WBCAR_TOP_REAR"),
            ("lower_fore_i_m", "WBCAR_BOTTOM_FRONT"),
            ("lower_aft_i_m", "WBCAR_BOTTOM_REAR"),
            ("upper_o_m", "WBTYRE_TOP"),
            ("lower_o_m", "WBTYRE_BOTTOM"),
            ("tie_o_m", "WBTYRE_STEER"),
            ("rack_pickup_m", "WBCAR_STEER"),
        ]:
            a, b, d = vector(c[key])
            p = np.array([d, -a, b]) + hard["wheel_center_m"]
            metric(
                name + "_" + point + "_max_error_m",
                0,
                np.max(abs(p - hard[point])),
                1.0e-8,
            )
        x = V["wb"] * (1 - front_factor - i)
        for sign in [1, -1]:
            points.append([x, sign * track / 2, h + float(c["BASEY"])])
    aero = read("aero")["WING_0"]
    assert float(aero["CL_GAIN"]) == 0 and aero["LUT_AOA_CL"] == "zero.lut"
    assert float(aero["CD_GAIN"]) == CFG["body_cda_m2"] and aero["LUT_AOA_CD"] == "body_cd.lut"
    assert (CAR / "data/body_cd.lut").read_text().split() == ["-180|1", "0|1", "180|1"]
    assert float(car["CONTROLS"]["FFMULT"]) == CFG["steer_ff"]
    assert CFG["rolling_drag"] == 0 and 0 < CFG["crr"] < .1
    assert car["HEADER"]["VERSION"] == "extended-2"
    assert (CAR / "data/zero.lut").read_text().split() == ["-180|0", "0|0", "180|0"]
    C = np.vstack([[0, 0, h], points])
    m = np.r_[sprung, hubs]
    centre = np.average(C, axis=0, weights=m)
    tensor = np.diag(j)
    for w, p in zip(m, C - centre):
        tensor += w * (np.dot(p, p) * np.eye(3) - np.outer(p, p))
    data = dict(
        nominal_CG_h_m=V["cg"][2],
        point_hub_CG_h_m=centre[2],
        point_hub_diagonal_kg_m2=np.diag(tensor).tolist(),
        combined_BobSim_kg_m2=V["I"],
        box_J_kg_m2=j.tolist(),
        corner_masses_kg=hubs.tolist(),
        uncorrected_sprung_CG_fraction=front_factor,
        assembled_static_front=weight,
        normal_approach="Point masses at the loaded tire center locations ignore upright rotational inertia.",
        active_yaw_adjustment_kg_m2=CFG["yaw_fraction"]
        * sum(k * ((p[0] - centre[0]) ** 2 + p[1] ** 2) for k, p in zip(hubs, points)),
        static_AC_N=[
            float(ac(tag, "compliance")[c + "_Fz_N"].iloc[:60].mean())
            for c in ("FL", "FR", "RL", "RR")
        ],
    )
    assert abs(centre[2] - V["cg"][2]) < 0.002
    from PIL import Image

    for image in TREE.rglob("*.png"):
        with Image.open(image) as f:
            f.verify()
    for asset in (CAR / (ID + ".kn5"), CAR / "collider.kn5", TRACK / (PAD + ".kn5")):
        b = asset.read_bytes()
        assert b[:10] == b"sc6969" + struct.pack("<I", 5)
    for sound in ["fan", "reduction", "rotor", "stator"]:
        with wave.open(str(CAR / "extension" / (sound + ".wav"))) as f:
            assert (
                f.getframerate() == 48000
                and f.getnframes() == 96000
                and f.getnchannels() == 1
            )
    import pandas as pd

    detail = RESULT / "scores"
    detail.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(
        detail / "construction.csv", index=False, float_format="%.12g"
    )
    dump(detail / "mass.json", data)
    print(
        len(rows),
        "assembly checks, H =",
        centre[2],
        "point-hub diagonal =",
        np.diag(tensor),
        "steady Fz",
        data["static_AC_N"],
    )


if __name__ == "__main__":
    main(sys.argv[1])
