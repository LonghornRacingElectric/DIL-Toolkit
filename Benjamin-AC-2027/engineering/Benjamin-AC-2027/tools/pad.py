"""Offline flat practice and correlation site. No third-party models or track data."""

from kn5 import *


def line(mesh, a, b, width, y=0.002):
    x, z = a
    dx, dz = np.subtract(b, a)
    vec = np.asarray([dz, 0.0, -dx]) * width / (2 * math.hypot(dx, dz))
    p, q = np.array([x, y, z]), np.array([*b[:1], y, b[1]])
    mesh.quad(p - vec, p + vec, q + vec, q - vec, [0, 1, 0])


def arc(mesh, center, r, width=0.065, parts=112):
    t = np.arange(parts + 1) * math.tau / parts
    path = np.column_stack([r * np.cos(t), r * np.sin(t)]) + center
    for a, b in zip(path, path[1:]):
        line(mesh, a, b, width)


def main():
    s = Scene()
    rng = np.random.default_rng(2027)
    noise = np.clip(rng.normal(53, 6, (512, 512, 1)) + np.array([0, 2, 5]), 0, 255).astype("uint8")
    s.material("ROAD", Image.fromarray(noise), 0.235, 0.225, 0.009)
    s.material("chalk", "#bfbeb5", 0.22, 0.25, 0.015)
    s.material("ocher", "#ec9920", 0.22, 0.26, 0.015)
    s.material("indigo", "#24536c", 0.26, 0.24, 0.02)
    s.material("cone", "#f6430b", 0.31, 0.25, 0.027)
    s.material("grass", "#283a1d", 0.18, 0.24, 0.01)
    s.material("ridge", "#303f48", 0.20, 0.19, 0.01)
    s.material("copper", "#b94209", 0.28, 0.22, 0.04)
    t = s.root
    for mode, coord in {
        "PIT": (0, 0.15, 0),
        "START": (0, 0.15, 4),
        "HOTLAP_START": (0, 0.15, 8),
        "TIME_0_L": (7, 0, 14),
        "TIME_0_R": (-7, 0, 14),
        "TIME_1_L": (7, 0, 90),
        "TIME_1_R": (-7, 0, 90),
    }.items():
        t.child("AC_" + mode + ("_0" if "TIME" not in mode else ""), coord)
    # Keep all markings nonphysical so they do not change the contact height.
    road = t.mesh("ROAD", "1ROAD_BENJAMIN", shadow=False)
    N = 40
    M = 55
    dx = 20
    g = np.stack(np.meshgrid(np.arange(-N, N + 1) * dx, np.arange(-M, M + 1) * dx), -1).reshape(-1, 2)
    p = np.column_stack([g[:, 0], np.zeros(len(g)), g[:, 1]])
    ix = np.arange(len(g) - (N * 2 + 1))
    ix = ix[(ix % (2 * N + 1)) != 2 * N]
    j = ix + 2 * N + 1
    road.add(p, np.stack([ix, j, j + 1, ix, j + 1, ix + 1], 1), [0, 1, 0], g / 9)
    white = t.mesh("chalk", "MARKINGS", shadow=False)
    yellow = t.mesh("ocher", "CENTERLINE", shadow=False)
    blue = t.mesh("indigo", "APEX_BLUE", shadow=False)
    orange = t.mesh("cone", "CONE_MARKERS")
    boards = t.mesh("ridge", "MEASUREMENT_POSTS")

    def marker(x, z, sign, label):
        material = "mark_" + str(label)
        if material not in s.materials:
            tex = Image.new("RGB", (384, 224), "#10151d")
            dr = ImageDraw.Draw(tex)
            dr.rectangle((0, 0, 384, 24), fill="#e1490e")
            dr.text((192, 120), str(label), font=font(158), fill="#dfdcd1", anchor="mm")
            s.material(material, tex, 0.27, 0.33, 0.015)
        boards.box((x, 0.32, z), (0.044, 0.64, 0.05))
        boards.box((x, 0.64, z), (0.88, 0.535, 0.052))
        top = 0.894
        low = 0.386
        left = x + 0.43 * sign
        right = x - 0.43 * sign
        zf = z - sign * 0.027
        t.mesh(material, "SIGN_" + str(label) + "_" + str(sign)).quad(
            (left, low, zf), (right, low, zf), (right, top, zf), (left, top, zf), (0, 0, -sign)
        )

    def cone(x, z):
        orange.box([x, 0.017, z], [0.24, 0.034, 0.24])
        orange.tube([x, 0.03, z], [x, 0.35, z], 0.1, n=9, r2=0.018)
        white.tube([x, 0.187, z], [x, 0.238, z], 0.061, n=9, r2=0.048)

    for sign in [-1, 1]:
        for i in (1, -1):
            line(white, (i * 2, 0), (i * 2, sign * 300), 0.08)
        for z in range(0, 301, 25):
            for left in [1, -1]:
                x = left * 2
                line(yellow, (x, sign * z), (x + left * 1.2, sign * z), 0.13, 0.003)
                cone(x + left * 1.3, sign * z)
            if z > 0:
                marker(-3.9 * sign, sign * z, sign, z)
        for j in range(10):
            x = -1.98 + j * 0.396
            z = sign * 75
            for i in range(2):
                if (i + j) % 2 == 0:
                    line(white, (x, z + sign * 0.33 * i), (x + 0.396, z + sign * 0.33 * i), 0.33, 0.004)
                else:
                    line(blue, (x, z + sign * 0.33 * i), (x + 0.396, z + sign * 0.33 * i), 0.33, 0.004)
        for j in range(8):
            line(blue, (sign * 2.9, sign * (4 + j * 3)), (sign * 3.42, sign * (5.5 + j * 3)), 0.14)
        # Tangent active circles and constant-radius guides, with open entries.
        for x, r in [(sign * 34, 9.125), (sign * 97, 25.0)]:
            arc(yellow, [x, 0], r, 0.075)
            for offset in [-1.5, 1.5]:
                arc(white, [x, 0], r + offset, 0.105)
            for j in range(24):
                a = j * math.tau / 24
                if abs(math.sin(a)) > 0.30:
                    for rr in (r - 1.72, r + 1.72):
                        cone(x + rr * math.cos(a), rr * math.sin(a))
            line(blue, (x - 1, 0), (x + 1, 0), 0.12)
            line(blue, (x, -1), (x, 1), 0.12)
        for j in range(12):
            z = sign * (30 + 15 * j)
            cone(sign * 13, z)
            line(blue, (sign * 12, z), (sign * 14, z), 0.12)
        for j in range(15):
            x = sign * (5 + j * 0.52)
            line(yellow, (x, -0.15), (x, 0.15), 0.27)
    # Distant visual cues only.
    back = t.mesh("ridge", "HORIZON", shadow=False)
    field = t.mesh("grass", "VERGE", shadow=False)
    field.quad(
        (-2000, -0.4, -2000), (2000, -0.4, -2000), (2000, -0.4, 2000), (-2000, -0.4, 2000), [0, 1, 0]
    )
    for ring in range(2):
        a = np.linspace(0, math.tau, 261)
        d = 1510 + ring * 160
        noise = rng.uniform(-6, 6, len(a))
        y = (
            (38 + ring * 16)
            + 17 * np.sin(a * 4 + ring * 2)
            + 12 * np.cos(a * 11 + ring)
            + 5 * np.cos(a * 24)
            + noise
        )
        y[-1] = y[0]
        for j in range(len(a) - 1):
            x, z = d * math.cos(a[j]), d * math.sin(a[j])
            x2, z2 = d * math.cos(a[j + 1]), d * math.sin(a[j + 1])
            (field if not ring else back).quad(
                (x, -8, z), (x2, -8, z2), (x2, y[j + 1], z2), (x, y[j], z), [-x / d, 0, -z / d]
            )
    wall = t.mesh("copper", "REFERENCE_BLOCKS")
    for x in [-154, 154]:
        for z in range(-192, 193, 24):
            wall.box([x, 1.1, z], [1, 2.2, 8])
    s.save(TRACK / (PAD + ".kn5"))
    surf = dict(
        KEY="ROAD",
        FRICTION=1,
        DAMPING=0,
        WAV="",
        WAV_PITCH=0,
        FF_EFFECT="NULL",
        DIRT_ADDITIVE=0,
        IS_VALID_TRACK=1,
        BLACK_FLAG_TIME=0,
        SIN_HEIGHT=0,
        SIN_LENGTH=0,
        IS_PITLANE=0,
        VIBRATION_GAIN=0,
        VIBRATION_LENGTH=0,
    )
    ini(TRACK / "data/surfaces.ini", {"SURFACE_0": surf})
    ini(TRACK / "data/lighting.ini", {"LIGHTING": dict(SUN_PITCH_ANGLE=44, SUN_HEADING_ANGLE=36)})
    ini(
        TRACK / "data/map.ini",
        {
            "PARAMETERS": dict(
                WIDTH=512,
                HEIGHT=512,
                MARGIN=0,
                SCALE_FACTOR=1,
                MAX_SIZE=512,
                X_OFFSET=256,
                Z_OFFSET=256,
                DRAWING_SIZE=4,
            )
        },
    )
    ini(
        TRACK / "data/cameras.ini",
        {
            "HEADER": dict(VERSION=3, CAMERA_COUNT=1, SET_NAME="Pad"),
            "CAMERA_0": dict(
                NAME="OVERLOOK",
                POSITION=[-9, 5, -12],
                FORWARD=[0, 0, 1],
                UP=[0, 1, 0],
                MIN_FOV=25,
                MAX_FOV=65,
                IN_POINT=0,
                OUT_POINT=1,
                SHADOW_SPLIT0=12,
                SHADOW_SPLIT1=70,
                SHADOW_SPLIT2=250,
                NEAR_PLANE=0.08,
                FAR_PLANE=3000,
                MIN_EXPOSURE=0.2,
                MAX_EXPOSURE=0.35,
                DOF_FACTOR=0,
                DOF_RANGE=0,
                DOF_FOCUS=0,
                DOF_MANUAL=0,
                IS_FIXED=0,
                SPLINE="",
                SPLINE_ANIMATION_LENGTH=0,
                SPLINE_ROTATION=0,
                FOV_GAMMA=1,
            ),
        },
    )
    dump(
        TRACK / "ui/ui_track.json",
        dict(
            name="LHRe | Benjamin Dynamics Pad",
            description="Level practice area. 300 m marks each way, 15 m slalom, 9.125 and 25 m circles either side. Fixed flat dry surface. Single-car practice only.",
            tags=["testing", "drift", "practice", "FSAE"],
            geotags=["30.28", "-97.73"],
            country="USA",
            city="Austin",
            length="600",
            width="1600",
            pitboxes="1",
            run="both",
            author="LHRe",
            version="1.0",
            url="",
        ),
    )
    m = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(m)
    for x, r in ((34, 9.125), (97, 25)):
        for si in [-1, 1]:
            u, v = 256 + x * si, 256
            draw.ellipse((u - r, v - r, u + r, v + r), outline="white", width=3)
    draw.line((256, 16, 256, 496), fill="white", width=3)
    m.save(TRACK / "map.png")
    m.save(TRACK / "ui/outline.png")
    pre = Image.new("RGB", (1200, 600), "#1b2b37")
    d = ImageDraw.Draw(pre)
    d.rectangle((0, 0, 1200, 12), fill="#ed7224")
    d.text((62, 75), "LHRe     /     DYNAMICS     /     27", font=font(32), fill="#f3a071")
    d.text((56, 165), "BENJAMIN", font=font(103), fill="white")
    d.text((60, 285), "DYNAMICS PAD", font=font(69), fill="white")
    d.text(
        (65, 476),
        "300 m straight    /    15 m slalom    /    9.125 + 25 m arcs",
        font=font(26, False),
        fill="#a9c3ce",
    )
    pre.paste(m, (625, 45), m)
    pre.save(TRACK / "ui/preview.png")


if __name__ == "__main__":
    main()
