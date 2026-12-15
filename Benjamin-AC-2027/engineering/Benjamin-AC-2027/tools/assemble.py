"""Create one self-contained physics script and native inputs from frozen sources."""

from common import *


def lua(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, str):
        return json.dumps(x)
    if isinstance(x, (float, int)):
        return str(x)
    if isinstance(x, (tuple, list)):
        return "{" + ",".join(map(lua, x)) + "}"
    if isinstance(x, dict):
        return "{\n" + ",\n".join("  " + k + "=" + lua(v) for k, v in x.items()) + "\n}"
    raise NotImplementedError(type(x))


def make():
    fields = {
        k: CFG[k]
        for k in (
            "drag_comp",
            "slow_speed",
            "spins",
            "motor_J",
            "gear_J",
            "brake_max",
            "substeps",
            "skid_fade",
            "lead_s",
            "lead_tau",
            "yaw_fraction",
        )
    }
    fields["beta"] = V["brakes"]["front_bias"]
    fields["drive"] = V["driveline"]["pDriveline"]
    fields["motor"] = V["driveline"]["pMotor"]
    fields["vcu"] = V["driveline"]["pVCU"]
    fields["defaults"] = V["controller_defaults"]
    fields["power"] = V["limits"]["peak_power_w"]
    J = np.array(V["reduced_I"])
    fields["products"] = [float(J[0, 1]), float(J[0, 2]), float(J[1, 2])]
    fields["yaw_hubs"] = sum(
        2 * V[a]["unsprung"]["mass_kg"] * ((V[a]["track"] / 2) ** 2 + (V["cg"][0] + offset) ** 2)
        for a, offset in [("front", 0), ("rear", V["wb"])]
    )
    fields["wheelbase"] = V["wb"]
    fields["mass"] = V["mass"]
    fields["sprung"] = V["sprung"]
    fields["cg_shift"] = V["cg"][0] - V["sprung_cg"][0]
    fields["cg_z"] = V["cg"][2] - V["sprung_cg"][2]
    parts = [
        "-- Generated for Benjamin. Source and audit in Benjamin-AC-2027.",
        "local config=" + lua(fields),
        "local road=" + lua(P),
        "local r20=(function()\n" + (SRC / "r20.lua").read_text() + "\nend)()(road)",
        (SRC / "vehicle.lua").read_text(),
    ]
    return "\n".join(parts)


if __name__ == "__main__":
    put(CAR / "data/script.lua", make())
