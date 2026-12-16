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
            "crr",
            "slow_speed",
            "spins",
            "motor_J",
            "gear_J",
            "brake_max",
            "practice_brake_max",
            "speed_limit_mps",
            "speed_taper_Nm_per_mps",
            "progressive_linear_share",
            "substeps",
            "skid_fade",
            "lead_s",
            "lead_tau",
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
    parts = [
        "-- Generated for 2027. Source and audit in Benjamin-AC-2027.",
        "local config=" + lua(fields),
        "local road=" + lua(P),
        "local r20=(function()\n" + (SRC / "r20.lua").read_text() + "\nend)()(road)",
        (SRC / "vehicle.lua").read_text(),
    ]
    return "\n".join(parts)


if __name__ == "__main__":
    put(CAR / "data/script.lua", make())
