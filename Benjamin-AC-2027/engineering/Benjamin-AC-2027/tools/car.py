from common import *
from physics import write
from kn5 import font, Image, ImageDraw
import shutil


def misc():
    write(
        "lods",
        COCKPIT_HR=dict(DISTANCE_SWITCH=6),
        DRIVER_HR=dict(DISTANCE_SWITCH=20),
        LOD_0=dict(FILE=ID + ".kn5", IN=0, OUT=2500),
    )
    write(
        "driver3d",
        MODEL=dict(NAME="driver", POSITION=[0, 0, 0]),
        STEER_ANIMATION=dict(NAME="steer.ksanim", LOCK=120),
        SHIFT_ANIMATION=dict(
            BLEND_TIME=80,
            POSITIVE_TIME=80,
            STATIC_TIME=2,
            NEGATIVE_TIME=80,
            PRELOAD_RPM=3000,
            INVERT_SHIFTING_HANDS=0,
        ),
        HIDE_OBJECT_0=dict(NAME="DRIVER:HELMET"),
        HIDE_OBJECT_1=dict(NAME="DRIVER:GEO_Driver_FACE"),
        HEAD_MOVEMENT=dict(FILTER=0.13, MAX_G=2, ROLL_MAX_DEG=-6, PITCH_MAX_DEG=-5, YAW_MAX_DEG=10),
    )
    write("colliders", COLLIDER_0=dict(CENTRE=[0, 0.063 - H, 0.042], SIZE=[0.57, 0.022, 1.75]))
    write("ambient_shadows", SETTINGS=dict(WIDTH=0.68, LENGTH=1.3))
    write(
        "damage",
        SCRATCHES=dict(MAX_SPEED=100, MIN_SPEED=90),
        OSCILLATIONS=dict(ENABLED=0),
        DAMAGE=dict(INITIAL_LEVEL=0),
    )
    write(
        "lights",
        HEADER=dict(VERSION=3),
        BRAKE_0=dict(NAME="CHASSIS_light", COLOR=[18, 1, 0.3], OFF_COLOR=[0.08, 0.006, 0]),
    )
    put(CAR / "data/fixed.rto", "1//1|1.000")
    write(
        "setup",
        DISPLAY_METHOD=dict(SHOW_CLICKS=0),
        GEARS=dict(USE_GEARSET=0),
        GEAR_1=dict(
            RATIOS="fixed.rto",
            NAME="Fixed reduction",
            POS_X=0.5,
            POS_Y=0,
            HELP="Fixed single-speed gearbox.",
        ),
        CUSTOM_SCRIPT_ITEM_0=dict(
            ID="B27_PEDAL_MODE",
            SHOW_CLICKS=0,
            TAB="DRIVER",
            NAME="Pedals 0 road  1 easy  2 linear",
            MIN=0,
            MAX=2,
            STEP=1,
            DEFAULT=0,
            POS_X=0.5,
            POS_Y=0,
            HELP="0 = progressive throttle. 1 = practice ramp and 65% throttle. 2 = linear throttle. Road and linear use 45% of the original brake torque.",
        ),
        CUSTOM_SCRIPT_ITEM_1=dict(
            ID="B27_MATCH",
            SHOW_CLICKS=0,
            TAB="DRIVER",
            NAME="BobSim correlation",
            MIN=0,
            MAX=1,
            STEP=1,
            DEFAULT=1,
            POS_X=0.5,
            POS_Y=1,
            HELP="1 = steering lead and inertia cross terms. 0 = native rack timing and diagonal body inertia.",
        ),
        CUSTOM_SCRIPT_ITEM_2=dict(
            ID="B27_PAIRING",
            SHOW_CLICKS=0,
            TAB="DRIVER",
            NAME="Mirror right R20",
            MIN=0,
            MAX=1,
            STEP=1,
            DEFAULT=1,
            POS_X=0.5,
            POS_Y=2,
            HELP="1 = mirrored right tires (default). 0 = original signed R20 offsets at all four wheels.",
        ),
    )
    write(
        "ai",
        HEADER=dict(VERSION=3),
        GEARS=dict(UP=6650, DOWN=2, SLIP_THRESHOLD=1.8, GAS_CUTOFF_TIME=0.1),
        PEDALS=dict(GASGAIN=1.2, BRAKE_HINT=0.8, TRAIL_HINT=0.5),
        STEER=dict(STEER_GAIN=1.4),
        LOOKAHEAD=dict(BASE=12, GAS_BRAKE_LOOKAHEAD=2.5),
        ULTRA_GRIP=dict(VALUE=1),
        PHYSICS_HINTS=dict(AERO_HINT=0),
    )
    write("escmode", SETTINGS=dict(POSITION=[1.46, 1.1, 2.72], FOV=42))
    write(
        "cameras",
        **{
            f"CAMERA_{i}": dict(
                POSITION=p,
                FORWARD=[0, -math.sin(a), math.cos(a)],
                UP=[0, math.cos(a), math.sin(a)],
                FOV=fov,
                EXPOSURE=29,
                EXTERNAL_SOUND=1,
            )
            for i, (p, a, fov) in enumerate(
                [
                    ([0, 1.15, -0.485], 0.25, 58),
                    ([0.49, 0.375, 0.47], 0.21, 62),
                    ([0, 0.42, 1.04], 0.12, 61),
                    ([-0.44, 0.42, -0.29], 0.23, 66),
                    ([0.003, 0.53, -1.15], math.pi - 0.13, 63),
                    ([0, 1.3, -1.74], 0.33, 54),
                ]
            )
        },
    )
    write(
        "sounds",
        BACKFIRE=dict(TRIGGERGAS=0, MAXGAS=0, MINRPM=9000, MAXRPM=9500),
        SKIDS=dict(ENTRY_POINT=0.42, MIX_VOLUME=0.55, PITCH_BASE=0.44, PITCH_GAIN=0.14),
        WIND=dict(
            SPEED_GAIN_0=0.0004, SPEED_GAIN_1=0.00016, VOLUME_GAIN=0.44, PITCH_REFERENCE=30, PITCH_GAIN=0.2
        ),
        TYRE_ROLLING=dict(SPEED_GAIN_0=0, SPEED_GAIN_1=0.0002),
    )
    write("digital_instruments", HEADER=dict(VERSION=2))
    write("dash_cam", DASH_CAM=dict(POS=[0, 0.774, 0.08], EXP=29, PITCH=-3))
    write("mirrors", MIRROR_0=dict(NAME="B27_MIRROR_L"), MIRROR_1=dict(NAME="B27_MIRROR_R"))
    write("blurred_objects", HEADER=dict(VERSION=1))
    write("suspension_graphics", HEADER=dict(VERSION=1))
    ext = CAR / "extension"
    ini(
        ext / "ext_config.ini",
        dict(
            ABOUT=dict(AUTHOR="LHRe", VERSION="1.0"),
            SCRIPTABLE_DISPLAY_0=dict(
                ACTIVE=1,
                MESHES="BENJAMIN_DISPLAY_HR, BENJAMIN_DISPLAY_LR",
                RESOLUTION=[512, 256],
                DISPLAY_POS=[0, 0],
                DISPLAY_SIZE=[512, 256],
                SCRIPT="dashboard.lua",
                SKIP_FRAMES=0,
                KEEP_BACKGROUND=1,
            ),
            EMISSIVE_BRAKE_0=dict(NAME="CHASSIS_light", COLOR=[14, 0.31, 0.022], LAG=0.15),
        ),
    )
    shutil.copyfile(SRC / "dashboard.lua", ext / "dashboard.lua")
    from assemble import make

    put(CAR / "data/script.lua", make())
    (CAR / "sfx").mkdir(exist_ok=True)
    put(CAR / "sfx" / "GUIDs.txt", "")


def identity():
    ui = CAR / "ui"
    ui.mkdir(exist_ok=True, parents=True)
    skin = CAR / "skins/27_ember"
    skin.mkdir(exist_ok=True, parents=True)
    preview = ROOT / "assets/preview.jpg"
    if preview.is_file():
        shutil.copyfile(preview, skin / "preview.jpg")
    ent = [0, 10, 25, 50, *range(100, 6501, 100)]
    tq = [full_torque(n) for n in ent]
    peak = max(t * n * math.pi / 30 / 745.7 for n, t in zip(ent, tq))
    dump(
        ui / "ui_car.json",
        dict(
            name="2027 | R20",
            brand="LHRe",
            class_="race",
            description="Longhorn Racing Electric • 2027 BobSim Fv43 / Rv60 medium. Wingless body drag, zero downforce and load-dependent rolling resistance. R20 aligning moment feeds the steering rack. Mirrored right tires, progressive throttle and 45% brake torque by default. Drive limited to 75 mph. Dry R20 hybrid, 12 psi. 80 kW electrical limit. Single speed, rear wheel drive. CSP 0.2.11 required. Select first gear to drive. Original concept body and synthesized motor sound. Use for solo practice.",
            tags=["race", "electric", "Formula Student", "FSAE", "RWD", "single seater"],
            country="USA",
            year=2027,
            author="LHRe",
            version="1.0",
            url="",
            specs={
                "bhp": f"{peak:.0f} bhp",
                "torque": f"{max(tq):.1f} Nm",
                "weight": "258 kg",
                "topspeed": "121 km/h",
                "acceleration": "",
                "pwratio": f"{V['mass'] / peak:.2f} kg/hp",
                "range": "",
            },
            torqueCurve=[[n, round(t, 3)] for n, t in zip(ent, tq)],
            powerCurve=[[n, round(t * n * math.pi / 30 / 745.7, 3)] for n, t in zip(ent, tq)],
        ),
    )
    loc = ui / "ui_car.json"
    put(loc, loc.read_text(encoding="utf8").replace('"class_"', '"class"'))
    dump(
        skin / "ui_skin.json",
        dict(
            skinname="27 | Ember & ivory",
            drivername="LHRe",
            country="USA",
            team="Longhorn Racing Electric",
            number="27",
            priority=1,
        ),
    )
    for path, text, col in [
        (skin / "livery.png", "27", "#ca551d"),
        (ui / "badge.png", "LHRe", "#1d2b37"),
        (ui / "upgrade.png", "EV", "#25615e"),
    ]:
        im = Image.new("RGBA", (128, 128), col)
        dr = ImageDraw.Draw(im)
        dr.rectangle((0, 106, 128, 127), fill="#e6a166")
        dr.polygon([(0, 106), (128, 88), (128, 100), (0, 118)], fill="#f6ede0")
        dr.text((64, 53), text, anchor="mm", font=font(41 if len(text) > 2 else 75), fill="white")
        im.save(path)


def main():
    misc()
    identity()


if __name__ == "__main__":
    main()
