"""Fixed, simulator-independent driver demands. Steering positive to the left."""

import math


def blend(x):
    q = max(0.0, min(1.0, x))
    return q * q * (3 - 2 * q)


def ramp(t, d):
    return min(1.0, max(0.0, t / d))


def command(scene, t):
    if t < 0:
        return 0.0, 0.0, 0.0
    if scene.startswith("edge"):
        return float(scene[4:]) * 0.001 * ramp(t, 0.30), 0.0, 0.0
    if scene == "launch":
        # Deliberately near the traction cliff. Leave this case visible in the results.
        return 0.735 * ramp(t, 0.30) + 0.265 * blend((t - 2.82) / 0.75), 0.0, 0.0
    if scene == "accel":
        return 0.65 * ramp(t, 0.42) + 0.35 * blend((t - 3.38) / 0.76), 0.0, 0.0
    if scene == "fast":
        return 0.70 * ramp(t, 0.34) + 0.30 * blend((t - 3.1) / 0.82), 0.0, 0.0
    if scene == "pull":
        return 0.54 * ramp(t, 0.23), 0.0, 0.0
    if scene == "coast":
        return 0.0, 0.0, 0.0
    if scene == "cones":
        q = t - 0.20
        return (
            0.034,
            0.0,
            15 * math.sin(2 * math.pi * 0.52 * q) * blend(q / 0.34) * (1 - blend((q - 5.46) / 0.44)),
        )
    if scene == "chirp":
        q = t - 0.13
        return (
            0.024,
            0.0,
            9
            * math.sin(2 * math.pi * (0.3 * q + 0.15 * q * q))
            * blend(q / 0.24)
            * (1 - blend((q - 5.45) / 0.35)),
        )
    if scene == "transfer":
        a = 0.21 * blend((t - 0.24) / 0.2) * (1 - blend((t - 0.67) / 0.46))
        b = 0.49 * blend((t - 1.72) / 0.68)
        return (
            b,
            a,
            11 * blend((t - 0.32) / 0.37) - 28 * blend((t - 0.91) / 0.66) + 17 * blend((t - 1.94) / 0.77),
        )
    if scene == "long":
        return (
            (0.65 * ramp(t, 0.42) + 0.35 * blend((t - 3.38) / 0.76)) * (1 - blend((t - 7.6) / 0.2)),
            0.28 * blend((t - 8.73) / 0.32),
            0.0,
        )
    if scene == "chicane":
        return (
            (0.07 + 0.31 * blend((t - 2.13) / 0.6)),
            0.0,
            -21 * blend((t - 0.26) / 0.32) + 43 * blend((t - 0.92) / 0.68) - 22 * blend((t - 1.78) / 0.8),
        )
    if scene == "hairpin":
        return (
            0.32 * blend((t - 1.89) / 0.77),
            0.15 * blend((t - 0.12) / 0.28) * (1 - blend((t - 0.6) / 0.32)),
            -43 * blend((t - 0.54) / 0.73) * (1 - blend((t - 1.94) / 0.93)),
        )
    if scene == "stop":
        return 0.0, 0.295 * blend((t - 0.11) / 0.27), 0.0
    if scene == "step":
        return 0.0, 0.0, 12.0 * blend((t - 0.27) / 0.16)
    if scene == "slalom":
        return (
            0.027,
            0.0,
            14.0
            * math.sin(2 * math.pi * 0.78 * (t - 0.2))
            * blend((t - 0.2) / 0.27)
            * (1.0 - blend((t - 3.73) / 0.36)),
        )
    if scene == "weave":
        return (
            0.023,
            0.0,
            6.0
            * math.sin(2 * math.pi * 1.27 * (t - 0.2))
            * blend((t - 0.2) / 0.18)
            * (1.0 - blend((t - 2.29) / 0.27)),
        )
    if scene == "brake":
        return 0.0, 0.31 * blend((t - 0.2) / 0.26), 0.0
    if scene == "trail":
        return (
            0.0,
            0.235 * blend((t - 0.2) / 0.19) * (1.0 - blend((t - 0.61) / 0.56)),
            18.0 * blend((t - 0.45) / 0.53),
        )
    if scene == "exit":
        return (
            0.48 * blend((t - 1.1) / 0.66),
            0.0,
            24.0 * blend((t - 0.18) / 0.48) * (1.0 - blend((t - 1.12) / 1.18)),
        )
    if scene == "lock":
        return 0.0, 0.68 * blend((t - 0.2) / 0.52), 0.0
    if scene in ("wide", "practice"):
        return 1.0, 0.0, 0.0
    if scene == "sweep":
        return 0.0, 0.0, t * 12.0
    raise KeyError(scene)


# speed m/s at first input, duration in s
SCENES = {
    "launch": (0, 4.4),
    "accel": (0, 4.86),
    "fast": (0, 4.65),
    "pull": (0, 3.7),
    "step": (16, 2.05),
    "slalom": (16, 4.5),
    "weave": (22, 2.9),
    "brake": (22, 2.3),
    "trail": (16, 2.28),
    "exit": (12, 2.7),
    "lock": (18, 1.35),
    "wide": (0, 0.66),
    "practice": (0, 4.4),
    "sweep": (16, 3.3),
    "cones": (15.6, 6.36),
    "chirp": (14.5, 6.24),
    "transfer": (18, 3.12),
    "long": (0, 12.0),
    "coast": (24, 3.2),
    "chicane": (13, 3.4),
    "hairpin": (13, 3.5),
    "stop": (18, 2.45),
}
EDGES = ["edge" + str(n) for n in [690, 700, 710, 715, 720, 725, 730, 735, 740, 745, 750, 760, 780]]
SCENES.update({name: (0.0, 1.38) for name in EDGES})
