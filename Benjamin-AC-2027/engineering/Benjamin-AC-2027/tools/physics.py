from common import *
from itertools import chain

D = CAR / "data"
cf = CFG
c = V["driveline"]
gg = c["pDriveline"]["finalDriveRatio"]
mtr = c["pMotor"]
limits = V["limits"]


def car():
    # A homogeneous box under AC's axis order (width, height, length)
    roll, pitch, yaw = np.diag(V["sprung_I"])
    mass = V["mass"] - 0.75 * cf["fuel_l"] if cf["use_total_for_box"] else V["sprung"]
    dims = (
        np.sqrt(6 / mass * np.array([roll + yaw - pitch, roll + pitch - yaw, pitch + yaw - roll]))
        * cf["inertia_scale"]
    )
    steering_ratio = 4.22694
    steer_rod = (
        steering_ratio
        * V["front"]["steer"]["rack_travel_per_rev_m"]
        / 360
        * cf["steer_sign"]
        * cf["steer_mul"]
    )
    fuel = cf["fuel_l"]
    write(
        "car",
        HEADER=dict(VERSION="extended-2"),
        INFO=dict(SCREEN_NAME="LHRe 2027 R20", SHORT_NAME="2027"),
        BASIC=dict(
            GRAPHICS_OFFSET=[0, -H, 0],
            GRAPHICS_PITCH_ROTATION=0,
            TOTALMASS=V["mass"] - 0.75 * fuel + cf["mass_adjust"],
            INERTIA=dims,
        ),
        GRAPHICS=dict(
            DRIVEREYES=[0, 0.805, 0.028104736],
            ONBOARD_EXPOSURE=28,
            OUTBOARD_EXPOSURE=31,
            ON_BOARD_PITCH_ANGLE=-6,
            BUMPER_CAMERA_POS=[0, 0.34, 1.25],
            BONNET_CAMERA_POS=[0, 0.745, 0.65],
            MIRROR_POSITION=[0, 1, 0],
            VIRTUAL_MIRROR_ENABLED=1,
            SHAKE_MUL=0.45,
            USE_ANIMATED_SUSPENSIONS=0,
            FUEL_LIGHT_MIN_LITERS=0,
            BUMPER_CAMERA_PITCH=-2,
            BONNET_CAMERA_PITCH=-3,
            CHASE_CAMERA_PITCH=0,
        ),
        CONTROLS=dict(
            FFMULT=cf["steer_ff"],
            STEER_ASSIST=1,
            STEER_LOCK=120,
            STEER_RATIO=steering_ratio,
            LINEAR_STEER_ROD_RATIO=steer_rod,
        ),
        FUEL=dict(CONSUMPTION=0, FUEL=fuel, MAX_FUEL=1),
        FUELTANK=dict(POSITION=[0, 0, 0]),
        RIDE=dict(PICKUP_FRONT_HEIGHT=-H + 0.055, PICKUP_REAR_HEIGHT=-H + 0.055),
        RULES=dict(MIN_HEIGHT=0.001),
        PIT_STOP=dict(
            TYRE_CHANGE_TIME_SEC=8,
            FUEL_LITER_TIME_SEC=0.1,
            BODY_REPAIR_TIME_SEC=10,
            ENGINE_REPAIR_TIME_SEC=10,
            SUSP_REPAIR_TIME_SEC=10,
        ),
    )


def write(stem, **kwargs):
    ini(D / (stem + ".ini"), kwargs)


def susp():
    sections = {
        "HEADER": dict(VERSION=2),
        "BASIC": dict(WHEELBASE=V["wb"], CG_LOCATION=1 - XF / V["wb"] + cf["front_transfer_offset"]),
        "ARB": {k.upper(): V[k]["Kbar"] / V[k]["track"] ** 2 * cf["bar_factor"] for k in ["front", "rear"]},
    }
    names = {
        "WBCAR_TOP_FRONT": "upper_fore_i_m",
        "WBCAR_TOP_REAR": "upper_aft_i_m",
        "WBCAR_BOTTOM_FRONT": "lower_fore_i_m",
        "WBCAR_BOTTOM_REAR": "lower_aft_i_m",
        "WBTYRE_TOP": "upper_o_m",
        "WBTYRE_BOTTOM": "lower_o_m",
        "WBTYRE_STEER": "tie_o_m",
        "WBCAR_STEER": "rack_pickup_m",
    }
    for i, axle in enumerate(["front", "rear"]):
        a = V[axle]
        hard = {**a["pickups"], **a["steer"]}

        def xyz(p):
            x, y, z = np.array(p) - hard["wheel_center_m"]
            return [-y, z, x]  # inward, up, forward from design wheel

        spring = a["K"] * cf["spring_factor"][i]
        damper = a["C"] * cf["damper_factor"][i]
        fz = V["Fz"][2 * i]
        unsprung = a["unsprung"]["mass_kg"]
        rod = (fz - 9.80665 * unsprung) / spring + cf["rod_offset_m"][i]
        params = dict(
            TYPE="DWB",
            BASEY=R - fz / K - H - cf["cg_height_shift_m"],
            TRACK=a["track"],
            ROD_LENGTH=rod,
            HUB_MASS=unsprung,
            RIM_OFFSET=0,
            **{k: xyz(hard[n]) for k, n in names.items()},
            TOE_OUT=cf["toe_link_offset_m"][i],
            STATIC_CAMBER=a["camber_deg"] + cf["camber_offset_deg"][i],
            SPRING_RATE=spring,
            PROGRESSIVE_SPRING_RATE=0,
            BUMP_STOP_RATE=125000,
            BUMPSTOP_UP=0.035,
            BUMPSTOP_DN=0.035,
            PACKER_RANGE=rod + 0.032,
            DAMP_BUMP=damper,
            DAMP_FAST_BUMP=damper,
            DAMP_FAST_BUMPTHRESHOLD=0.15,
            DAMP_REBOUND=damper,
            DAMP_FAST_REBOUND=damper,
            DAMP_FAST_REBOUNDTHRESHOLD=0.15,
        )
        sections[axle.upper()] = params
    sections["GRAPHICS_OFFSETS"] = {
        k + "_" + s: 0 for k in ["WHEEL", "SUSP"] for s in ["LF", "RF", "LR", "RR"]
    }
    sections["DAMAGE"] = dict(MIN_VELOCITY=99, GAIN=0, MAX_DAMAGE=0, DEBUG_LOG=0)
    write("suspensions", **sections)


def tires():
    for ix, axis in enumerate("xy"):
        table(
            D / f"r20_{axis}.lut",
            [(f, tyre_mu(f)[ix] * cf["mu_" + axis + "_scale"]) for f in range(0, 3001, 25)],
        )
    table(D / "r20_wear.lut", [(0, 100), (100, 100), (10000, 100)])
    table(D / "r20_temp.lut", [(-50, 1), (15, 1), (60, 1), (150, 1), (450, 1)])
    d = {"HEADER": dict(VERSION=10), "COMPOUND_DEFAULT": dict(INDEX=0)}
    mx, my = tyre_mu(cf["fz0"])
    for i, name in enumerate(["FRONT", "REAR"]):
        d[name] = dict(
            NAME="R20 Hybrid 12 psi",
            SHORT_NAME="R20",
            WIDTH=V["tire"]["WIDTH"],
            RADIUS=R,
            RIM_RADIUS=V["tire"]["RIM_RADIUS"],
            ANGULAR_INERTIA=cf["spins"][i],
            DAMP=V[name.lower()]["Ct"] * cf["vertical_damping_multiplier"],
            RATE=K,
            DY0=my * cf["mu_y_scale"],
            DY1=0,
            DX0=mx * cf["mu_x_scale"],
            DX1=0,
            WEAR_CURVE="r20_wear.lut",
            SPEED_SENSITIVITY=0,
            RELAXATION_LENGTH=cf["tire_relax"],
            ROLLING_RESISTANCE_0=cf["rolling_drag"],
            ROLLING_RESISTANCE_1=0,
            ROLLING_RESISTANCE_SLIP=0,
            FLEX=0.00005,
            CAMBER_GAIN=cf["camber_gain"],
            DCAMBER_0=0,
            DCAMBER_1=P["PDY3"],
            FRICTION_LIMIT_ANGLE=cf["fa_deg"],
            XMU=0.24,
            PRESSURE_STATIC=cf["pressure"],
            PRESSURE_SPRING_GAIN=0,
            PRESSURE_FLEX_GAIN=0,
            PRESSURE_RR_GAIN=0,
            PRESSURE_D_GAIN=0,
            PRESSURE_IDEAL=cf["pressure"],
            FZ0=cf["fz0"],
            LS_EXPY=1,
            LS_EXPX=1,
            DX_REF=mx * cf["mu_x_scale"],
            DY_REF=my * cf["mu_y_scale"],
            DX_CURVE="r20_x.lut",
            DY_CURVE="r20_y.lut",
            FLEX_GAIN=cf["flex_gain"],
            FALLOFF_LEVEL=cf["falloff_level"],
            FALLOFF_SPEED=cf["falloff_speed"],
            CX_MULT=cf["cx_mult"],
            RADIUS_ANGULAR_K=0,
            BRAKE_DX_MOD=cf["brake_dx"],
            COMBINED_FACTOR=cf["combined_factor"],
            DX_CAMBER_REF=4,
            DX_CAMBER_MULT=1 - P["PDX3"] * math.radians(4) ** 2,
        )
    for name in ["THERMAL_FRONT", "THERMAL_REAR"]:
        d[name] = dict(
            SURFACE_TRANSFER=0.011,
            PATCH_TRANSFER=0.0002,
            CORE_TRANSFER=0.003,
            INTERNAL_CORE_TRANSFER=0.006,
            FRICTION_K=0.04,
            ROLLING_K=0.05,
            PERFORMANCE_CURVE="r20_temp.lut",
            GRAIN_GAMMA=1,
            GRAIN_GAIN=0,
            BLISTER_GAMMA=1,
            BLISTER_GAIN=0,
            COOL_FACTOR=1,
            SURFACE_ROLLING_K=0.1,
        )
    d["_EXTENSION"] = dict(SMOOTH_LOAD_SENS=0)
    write("tyres", **d)
    write(
        "brakes",
        HEADER=dict(VERSION=1),
        DATA=dict(
            MAX_TORQUE=cf["brake_max"],
            FRONT_SHARE=V["brakes"]["front_bias"],
            HANDBRAKE_TORQUE=0,
            COCKPIT_ADJUSTABLE=0,
            ADJUST_STEP=0.5,
        ),
    )


def motor():
    def torque(rpm):
        return min(
            limits["peak_motor_torque_nm"], limits["peak_power_w"] * 60 / (2 * math.pi * max(0.001, rpm))
        )

    knee = 60 * limits["peak_power_w"] / (2 * math.pi * limits["peak_motor_torque_nm"])
    table(
        D / "power.lut",
        [(rpm, torque(rpm) * cf["motor_multiplier"]) for rpm in sorted([0, knee, *range(3500, 7001, 50)])],
    )
    table(D / "throttle.lut", [(0, 0), (50, 50), (100, 100)])
    write(
        "engine",
        HEADER=dict(VERSION=1, POWER_CURVE="power.lut", COAST_CURVE="FROM_COAST_REF"),
        ENGINE_DATA=dict(
            ALTITUDE_SENSITIVITY=0,
            INERTIA=cf["motor_J"],
            LIMITER=mtr["rpm_max_peak"],
            LIMITER_HZ=60,
            MINIMUM=cf["idle"],
            DEFAULT_TURBO_ADJUSTMENT=0,
        ),
        COAST_REF=dict(RPM=6500, TORQUE=cf["coast_ref"], NON_LINEARITY=0),
        COAST_DATA=dict(COAST0=0, COAST1=0, COAST=0),
        DAMAGE=dict(RPM_THRESHOLD=7300, RPM_DAMAGE_K=0),
    )
    write(
        "drivetrain",
        HEADER=dict(VERSION=2),
        TRACTION=dict(TYPE="RWD"),
        GEARS=dict(COUNT=1, GEAR_R=-1, GEAR_1=1, FINAL=gg),
        DIFFERENTIAL=dict(POWER=cf["drive_lock"], COAST=cf["coast_lock"], PRELOAD=cf["preload"]),
        GEARBOX=dict(
            CHANGE_UP_TIME=60,
            CHANGE_DN_TIME=60,
            AUTO_CUTOFF_TIME=40,
            SUPPORTS_SHIFTER=0,
            VALID_SHIFT_RPM_WINDOW=6500,
            CONTROLS_WINDOW_GAIN=1,
            INERTIA=cf["gear_J"],
        ),
        CLUTCH=dict(MAX_TORQUE=600),
        AUTOCLUTCH=dict(
            UPSHIFT_PROFILE="NONE", DOWNSHIFT_PROFILE="NONE", USE_ON_CHANGES=0, MIN_RPM=1, MAX_RPM=2
        ),
        AUTOBLIP=dict(ELECTRONIC=0, POINT_0=10, POINT_1=50, POINT_2=80, LEVEL=0),
        DAMAGE=dict(RPM_WINDOW_K=0),
        AUTO_SHIFTER=dict(UP=6800, DOWN=1, SLIP_THRESHOLD=2, GAS_CUTOFF_TIME=0),
    )
    write(
        "electronics",
        ABS=dict(PRESENT=0, ACTIVE=0, SLIP_RATIO_LIMIT=0.1, RATE_HZ=100, CURVE=""),
        TRACTION_CONTROL=dict(
            PRESENT=0, ACTIVE=0, SLIP_RATIO_LIMIT=0.1, RATE_HZ=100, MIN_SPEED_KMH=5, CURVE=""
        ),
    )
    table(D / "zero.lut", [(-180, 0), (0, 0), (180, 0)])
    table(D / "body_cd.lut", [(-180, 1), (0, 1), (180, 1)])
    write(
        "aero",
        HEADER=dict(VERSION=3),
        WING_0=dict(
            NAME="BODY",
            CHORD=1,
            SPAN=1,
            POSITION=[0, 0, 0],
            LUT_AOA_CL="zero.lut",
            LUT_GH_CL="",
            CL_GAIN=0,
            LUT_AOA_CD="body_cd.lut",
            LUT_GH_CD="",
            CD_GAIN=cf["body_cda_m2"],
            ANGLE=0,
            ZONE_FRONT_CL=0,
            ZONE_FRONT_CD=0,
            ZONE_REAR_CL=0,
            ZONE_REAR_CD=0,
            ZONE_LEFT_CL=0,
            ZONE_LEFT_CD=0,
            ZONE_RIGHT_CL=0,
            ZONE_RIGHT_CD=0,
            YAW_CL_GAIN=0,
        ),
    )


def main():
    D.mkdir(exist_ok=True, parents=True)
    car()
    susp()
    tires()
    motor()


if __name__ == "__main__":
    main()
