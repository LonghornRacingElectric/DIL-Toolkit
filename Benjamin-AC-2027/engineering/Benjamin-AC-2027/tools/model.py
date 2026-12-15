"""Original Benjamin open-wheel rendering geometry. Axle locations match the vehicle.
The body surfaces, color scheme and cockpit represent a concept, not production CAD."""

from kn5 import *


def plate(text, bg, ink, w=512, h=128, bold=True):
    p = Image.new("RGB", (w, h), bg)
    dr = ImageDraw.Draw(p)
    n = int(0.91 * h)
    while dr.textlength(text, font=font(n, bold)) > w * 0.94:
        n -= 2
    dr.text((w // 2, h // 2), text, font=font(n, bold), anchor="mm", fill=ink)
    return p


def alloy(scene):
    for name, color, sp, exp in [
        ("graphite", "#252933", 0.17, 35),
        ("carbon", "#25272b", 0.19, 58),
        ("white", "#ede9df", 0.4, 40),
        ("ember", "#c63709", 0.27, 61),
        ("amber", "#ea5c0f", 0.27, 58),
        ("rubber", "#1b1b1d", 0.019, 16),
        ("side", "#101316", 0.038, 14),
        ("rim", "#4b5057", 0.55, 58),
        ("billet", "#9cabb0", 0.6, 60),
        ("gold", "#b5833e", 0.6, 40),
        ("cockpit", "#111416", 0.045, 30),
        ("seat", "#303138", 0.07, 8),
        ("red", "#b72214", 0.26, 19),
        ("cyan", "#26c2ca", 0.3, 23),
    ]:
        scene.material(name, color, 0.38, 0.28 if name not in ("rubber", "side") else 0.22, sp, exp)
    scene.material("badge", plate("27", "#ede9df", "#18212c", 256, 256), 0.38, 0.28, 0.1)
    scene.material("team", plate("LONGHORN  RACING", "#c63709", "#fff5e9", 1024, 128), 0.38, 0.28, 0.12)
    scene.material("type", plate("E L E C T R I C", "#222831", "#fefefe", 512, 64), 0.38, 0.28, 0.04)
    scene.material("dash", plate("LHRe   /   27", "#0d1319", "#f18c45", 512, 256), 0.63, 0.45, 0.03)
    scene.material("mirror", "#1c2635", 0.42, 0.15, 0.02)
    scene.material("light", "#eb2f14", 0.62, 0.58, 0.12, 16, 0.2)


def sidepanel(m, s, x, y, z, w, h, angle=0):
    def point(u, v):
        return [
            s * x,
            y + v * math.cos(angle) + u * math.sin(angle),
            z + s * (u * math.cos(angle) - v * math.sin(angle)),
        ]

    m.quad(
        point(w * 0.5, -h * 0.5),
        point(-w * 0.5, -h * 0.5),
        point(-w * 0.5, h * 0.5),
        point(w * 0.5, h * 0.5),
        [s, 0, 0],
    )


def shell(m, sections):
    # loft a mildly chamfered body around the longitudinal axis
    outlines = []
    for z, half, low, high in sections:
        c = min(half * 0.32, (high - low) * 0.22, 0.045)
        outlines.append(
            np.array(
                [
                    (x, y, z)
                    for x, y in [
                        (-half + c, low),
                        (half - c, low),
                        (half, low + c),
                        (half, high - c),
                        (half - c, high),
                        (-half + c, high),
                        (-half, high - c),
                        (-half, low + c),
                    ]
                ]
            )
        )
    for u, v in zip(outlines, outlines[1:]):
        for j in range(8):
            m.quad(u[j - 1], u[j], v[j], v[j - 1])
    for v, si in [(outlines[0], -1), (outlines[-1], 1)]:
        m.add(v, [(0, j, j + 1) for j in range(1, 7)], [0, 0, si])


def tubechain(m, pts, d, n=10):
    for a, b in zip(pts, pts[1:]):
        m.tube(a, b, d, n)


def main():
    sc = Scene()
    alloy(sc)
    t = sc.root
    # Nonstructural panels around a triangulated safety cell.
    m = {
        k: t.mesh(k, "CHASSIS_" + k)
        for k in (
            "graphite",
            "carbon",
            "white",
            "ember",
            "amber",
            "billet",
            "gold",
            "cockpit",
            "seat",
            "red",
            "badge",
            "team",
            "type",
            "light",
        )
    }
    m["carbon"].box([0, 0.057, 0.003], [0.57, 0.023, 1.745])
    shell(
        m["ember"],
        [
            (-0.994, 0.098, 0.17, 0.325),
            (-0.78, 0.235, 0.105, 0.445),
            (-0.52, 0.268, 0.08, 0.52),
            (-0.358, 0.273, 0.08, 0.516),
        ],
    )
    shell(
        m["white"],
        [
            (-0.99, 0.092, 0.22, 0.34),
            (-0.78, 0.168, 0.34, 0.454),
            (-0.52, 0.188, 0.414, 0.536),
            (-0.37, 0.193, 0.435, 0.531),
        ],
    )
    shell(
        m["ember"],
        [
            (0.215, 0.26, 0.075, 0.458),
            (0.39, 0.252, 0.075, 0.473),
            (0.72, 0.196, 0.089, 0.397),
            (1.013, 0.158, 0.096, 0.308),
            (1.305, 0.108, 0.124, 0.236),
            (1.36, 0.092, 0.147, 0.204),
        ],
    )
    shell(
        m["white"],
        [
            (0.376, 0.093, 0.436, 0.48),
            (0.72, 0.075, 0.374, 0.404),
            (1.01, 0.06, 0.28, 0.314),
            (1.306, 0.045, 0.209, 0.241),
        ],
    )
    m["carbon"].box((0, 0.134, 1.306), (0.207, 0.021, 0.112))
    m["seat"].box([0, 0.149, -0.105], [0.41, 0.076, 0.47])
    m["seat"].box([0, 0.35, -0.321], [0.40, 0.46, 0.069], transform(pitch=-17))
    m["cockpit"].box([0, 0.693, -0.439], [0.228, 0.223, 0.072], transform(pitch=-10))
    m["graphite"].box((0, 0.276, -0.379), (0.55, 0.41, 0.029))
    m["gold"].tube((0, 0.236, -0.94), (0, 0.236, -1.0), 0.064)
    m["light"].box([0, 0.292, -1.003], [0.118, 0.045, 0.012])
    for si in [1, -1]:
        a = lambda x, y, z: [si * x, y, z]
        # Battery and cooling pods
        m["graphite"].box(a(0.359, 0.202, -0.025), (0.216, 0.245, 0.991))
        m["ember"].box(a(0.369, 0.219, -0.042), (0.22, 0.184, 0.955))
        m["white"].box(a(0.369, 0.324, -0.041), (0.224, 0.031, 0.967))
        m["carbon"].box(a(0.369, 0.073, -0.043), (0.229, 0.03, 1.01))
        m["cockpit"].box(a(0.365, 0.21, 0.468), (0.173, 0.175, 0.023))
        for j in range(7):
            m["rim" if "rim" in m else "billet"].box(
                a(0.366, 0.143 + j * 0.022, 0.482), (0.156, 0.003, 0.008)
            )
        sidepanel(m["team"], si, 0.480, 0.226, -0.124, 0.681, 0.098)
        sidepanel(m["type"], si, 0.468, 0.11, -0.119, 0.45, 0.037)
        sidepanel(m["badge"], si, 0.481, 0.22, 0.327, 0.178, 0.173)
        # Sill, impact bracing, harness, roll structure, mirrors.
        m["ember"].box(a(0.238, 0.263, -0.075), (0.065, 0.32, 0.70))
        m["carbon"].box(a(0.233, 0.427, -0.055), (0.069, 0.029, 0.662))
        m["red"].tube(a(0.136, 0.184, -0.10), a(0.084, 0.565, -0.345), 0.018, 12)
        tubechain(
            m["graphite"],
            [
                a(0.238, 0.107, -0.401),
                a(0.232, 0.59, -0.41),
                a(0.168, 1.027, -0.446),
                a(0.114, 1.085, -0.446),
                a(0, 1.088, -0.446),
            ],
            0.018,
        )
        m["graphite"].tube(a(0.159, 1.019, -0.443), a(0.173, 0.316, -0.8), 0.014)
        m["graphite"].tube(a(0.182, 0.33, -0.807), a(0.135, 0.318, -0.686), 0.021)
        m["graphite"].tube(a(0.219, 0.436, 0.289), a(0.2, 0.571, 0.273), 0.014)
        m["graphite"].tube(a(0.2, 0.571, 0.273), a(0, 0.584, 0.273), 0.014)
        m["amber"].tube(a(0.219, 0.447, 0.19), a(0.346, 0.563, 0.279), 0.009)
        m["carbon"].ellipsoid(a(0.346, 0.574, 0.273), (0.076, 0.037, 0.037))
        mirror = t.mesh("mirror", "B27_MIRROR_" + ("L" if si == 1 else "R"))
        angle = np.arange(36) * math.tau / 36
        b, h = np.cos(angle), np.sin(angle)
        face = np.column_stack([si * 0.346 + b * 0.068, 0.574 + h * 0.031, 0.232 + b * si * 0.009])
        uu = 0.21 if si > 0 else 0.79
        mirror.add(
            face,
            [(0, j, j + 1) for j in range(1, len(face) - 1)],
            normal([si * 0.132, 0, -1]),
            np.c_[uu - 0.185 * b, 0.5 - 0.34 * h],
        )
        m["gold"].tube(a(0.144, 0.327, -0.728), a(0.187, 0.321, -0.58), 0.041)
        # The links join true inboard points at nominal ride.
        for i, (axle, code, z) in enumerate([("front", "F", XF), ("rear", "R", XR)]):
            v = V[axle]
            corner = ("L" if si > 0 else "R") + code
            hub_y = R - V["Fz"][2 * i] / K
            point = a(v["track"] / 2, hub_y, z)
            wc = np.array(v["pickups"]["wheel_center_m"])
            hard = {**v["pickups"], **v["steer"]}

            def pt(key):
                x, y, h = np.array(hard[key]) - wc
                return a(v["track"] / 2 + y, hub_y + h, z + x)

            for label in ("upper", "lower"):
                for loc in ["fore", "aft"]:
                    mount = pt(label + "_" + loc + "_i_m")
                    m["graphite"].tube(mount, [si * 0.10, mount[1], mount[2]], 0.011)
                    m["gold"].ellipsoid(mount, (0.012, 0.012, 0.012), 10)
                m["graphite"].tube(pt(label + "_fore_i_m"), pt(label + "_aft_i_m"), 0.01)
            m["graphite"].tube(pt("upper_fore_i_m"), pt("lower_aft_i_m"), 0.009)
            m["graphite"].tube(pt("upper_aft_i_m"), pt("lower_fore_i_m"), 0.009)
            m["graphite"].tube(
                pt("rack_pickup_m"), a(0.10, pt("rack_pickup_m")[1], pt("rack_pickup_m")[2]), 0.012
            )
            m["billet"].tube(pt("lower_o_m"), pt("upper_o_m"), 0.010)
            for label in ("upper", "lower"):
                for loc in ["fore", "aft"]:
                    m["carbon"].tube(pt(label + "_" + loc + "_i_m"), pt(label + "_o_m"), 0.009, 10)
            m["billet"].tube(pt("rack_pickup_m"), pt("tie_o_m"), 0.0065, 9)
            m["graphite"].tube(pt("lower_o_m"), a(0.166, 0.36, z - 0.035), 0.0073)
            if i:
                m["billet"].tube(a(0.115, 0.21, z), a(0.6, 0.20, z), 0.013)
            hub = t.child("SUSP_" + corner, point)
            hub.mesh("billet", "UPRIGHT_" + corner).box(a(-0.083, 0, 0), (0.03, 0.134, 0.034))
            hub.mesh("red", "CALIPER_" + corner).box(a(-0.052, 0.017, -0.075), (0.04, 0.071, 0.041))
            wh = t.child("WHEEL_" + corner, point)
            # Smooth tread radiused to the sidewall. Inboard to outboard.
            wh.mesh("rubber", "TYRE_" + corner).ring(
                [
                    (si * x, r)
                    for x, r in [
                        (-0.056, 0.121),
                        (-0.091, 0.137),
                        (-0.096, 0.164),
                        (-0.094, 0.181),
                        (-0.088, 0.192),
                        (-0.078, 0.198),
                        (-0.061, R),
                        (0.061, R),
                        (0.078, 0.198),
                        (0.088, 0.192),
                        (0.094, 0.181),
                        (0.096, 0.163),
                        (0.091, 0.137),
                        (0.067, 0.121),
                    ]
                ],
                64,
            )
            wh.mesh("side", "STRIPE_" + corner).ring([(si * 0.0964, 0.162), (si * 0.0961, 0.171)], 64)
            wh.mesh("side", "BEAD_" + corner).ring(
                [(si * 0.091, 0.138), (si * 0.094, 0.133), (si * 0.094, 0.125)], 48
            )
            wh.mesh("rim", "BARREL_" + corner).ring(
                [
                    (si * x, r)
                    for x, r in [
                        (-0.085, 0.121),
                        (0.077, 0.125),
                        (0.093, 0.128),
                        (0.093, 0.115),
                        (0.077, 0.112),
                    ]
                ],
                48,
            )
            spokes = wh.mesh("graphite", "SPOKES_" + corner)
            bolts = wh.mesh("gold", "NUTS_" + corner)
            for theta in np.arange(7) * math.tau / 7:
                ca, sa = math.cos(theta), math.sin(theta)
                spokes.tube(
                    a(0.028, 0.019 * ca, 0.019 * sa), a(0.067, 0.119 * ca, 0.119 * sa), 0.013, 8, r2=0.009
                )
            spokes.tube(a(-0.037, 0, 0), a(0.041, 0, 0), 0.035, 24)
            bolts.tube(a(0.04, 0, 0), a(0.056, 0, 0), 0.017, 6)
            wh.mesh("amber", "WITNESS_" + corner).box(a(0.096, 0.153, 0), (0.003, 0.026, 0.013))
            rotor = wh.child("DISC_" + corner)
            rotor.mesh("billet", "ROTOR_" + corner).tube(a(-0.036, 0, 0), a(-0.029, 0, 0), 0.084, 40)
    # Nose number, centered on sloped panel.
    m["badge"].quad(
        [-0.079, 0.426, 0.63],
        [0.079, 0.426, 0.63],
        [0.079, 0.472, 0.424],
        [-0.079, 0.472, 0.424],
        [0, 0.975, 0.22],
    )
    from pilot import pilot

    pilot(sc)
    m["graphite"].tube([0, 0.424, 0.36], [0, 0.537, 0.247], 0.020)
    m["graphite"].tube([0, 0.621, -0.415], [0, 0.493, -0.414], 0.043)
    t.child("FUEL_CAP", (0, 0.461, -0.641))
    for level in ["HR", "LR"]:
        cockpit = t.child("COCKPIT_" + level)
        steer = cockpit.child("STEER_" + level, (0, 0.534, 0.235), pitch=-16)
        base = steer.mesh("graphite", "WHEEL_HOUSING_" + level)
        base.box((0, 0, 0), (0.221, 0.115, 0.025))
        for si in (1, -1):
            tubechain(
                base,
                [
                    (si * 0.055, -0.045, 0),
                    (si * 0.107, -0.067, 0),
                    (si * 0.134, -0.043, 0),
                    (si * 0.135, 0.051, 0),
                    (si * 0.11, 0.083, 0),
                    (si * 0.064, 0.061, 0),
                ],
                0.014,
            )
            steer.mesh("red" if si == 1 else "cyan", "PTT_" + level + str(si)).tube(
                (si * 0.095, 0.033, -0.014), (si * 0.095, 0.033, -0.025), 0.009
            )
        steer.mesh("dash", "BENJAMIN_DISPLAY_" + level).quad(
            [0.077, -0.04, -0.014],
            [-0.077, -0.04, -0.014],
            [-0.077, 0.04, -0.014],
            [0.077, 0.04, -0.014],
            [0, 0, -1],
        )
        steer.mesh("amber", "ZERO_" + level).box((0, 0.058, -0.009), (0.014, 0.009, 0.018))
    sc.save(CAR / (ID + ".kn5"))
    co = Scene()
    co.materials["GL"] = ["GL", {}, None]
    co.root.name = "FBX: collider"
    shape = co.root.child("COLLIDER").mesh("GL", "COLLIDER_SHAPE", shadow=False)
    shape.add(
        [(x, y, z) for z in (-0.955, 1.185) for y in (0.055, 0.417) for x in (-0.459, 0.459)],
        [
            (0, 2, 3),
            (0, 3, 1),
            (4, 5, 7),
            (4, 7, 6),
            (0, 4, 6),
            (0, 6, 2),
            (1, 3, 7),
            (1, 7, 5),
            (2, 6, 7),
            (2, 7, 3),
            (0, 1, 5),
            (0, 5, 4),
        ],
    )
    co.save(CAR / "collider.kn5")
    return sc


if __name__ == "__main__":
    main()
