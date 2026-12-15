"""Handwheel inputs in degrees, positive left. Independent of measured trajectories."""

from math import pi, sin
from scenes import command, SCENES, blend

H = {
    10: [12, 24, 32, 36, 40, 44, 46, 48, 50, 52, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 66, 70, 74],
    16: [6, 12, 16, 18, 20, 22, 24, 26, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 42, 45, 49],
    22: [3, 6, 8, 9, 10, 11, 12, 14, 16, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 35, 38],
}
CORE = ["step", "slalom", "chirp", "brake", "trail", "exit", "chicane", "hairpin"]
MODES = [
    "ramp",
    "dwell",
    "release",
    "corner",
    "drive20",
    "drive35",
    "drive22",
    "drive24",
    "drive26",
    "drive28",
    "drive30",
    "drive32",
    "drive34",
    "brk12",
    "brk22",
    "brk32",
]
EXTRA = ["rolling", "coast", "brk06_L", "brk06_R", "brk09_L", "brk09_R"] + [
    f"edge{act}_{side}" for act in ("hold", "lift", "brush", "brake", "power") for side in ("L", "R")
]
REFINE = [
    f"drive{level}_{side}"
    for side, levels in [("L", [31, 32.5, 33, 33.5]), ("R", [27, 28.5, 29, 29.5])]
    for level in levels
]
EXTEND = [f"drive{level}_L" for level in (36, 37, 38, 39, 40, 42)]
FINE = [
    f"drive{level}_{side}"
    for side, levels in [
        ("L", [32.25, 35.5, 37.25, 37.5, 37.75, 41, 45]),
        ("R", [28.25, 29.25, 29.75, 30.5, 31, 31.5]),
    ]
    for level in levels
]
PULSE = [
    f"pulse{tick:03}_{side}"
    for side, grid in [("L", [54, 72, 84, 90]), ("R", [66, 84, 96, 108])]
    for tick in grid
]
STOPPED = (
    EXTEND
    + PULSE
    + ["drive41_L", "drive45_L", "drive35.5_L", "drive37.25_L", "drive37.5_L", "drive37.75_L"]
)
LONG = [f"long{x}" for x in ["30_L", "32_L", "33_L", "35_L", "26_R", "28_R", "29_R", "30_R"]]
BASE = [
    "step",
    "slalom",
    "brake",
    "ramp_L",
    "ramp_R",
    "drive30_L",
    "drive30_R",
    "drive33_L",
    "drive29_R",
    "edgelift_L",
    "edgelift_R",
    "drive35_L",
    "drive35_R",
    "edgepower_L",
    "edgepower_R",
]
VERIFY = [
    "pulse090_L",
    "pulse108_R",
    "drive36_L",
    "drive32_R",
    "drive37_L",
    "drive37.25_L",
    "drive37.5_L",
    "drive37.75_L",
    "drive38_L",
    "drive29_R",
    "drive29.25_R",
    "drive29.5_R",
    "drive29.75_R",
    "drive30_R",
    "drive35_L",
]
SYMM = ["ramp_L", "ramp_R", "drive30_L", "drive30_R", "drive33_L", "drive33_R"]


def plan(name):
    if name in CORE or name == "coast":
        return SCENES[name]
    if name == "rolling":
        return 10.0, 3.6
    if name.startswith("edge") or name in PULSE:
        return 16.0, 4.08
    if name in LONG:
        return 16.0, 5.94
    op = name[:-2]
    assert name[-2:] in ["_L", "_R"]
    if op == "dwell":
        return 16.0, 4.2
    if op == "ramp":
        return 16.0, 7.32
    if op == "release":
        return 16.0, 3.6
    if op == "corner" or op.startswith(("drive", "brk")):
        return 16.0, 3.48
    raise ValueError(name)


def input_at(name, t):
    if name in CORE or name == "coast":
        return command(name, t)
    if name == "rolling":
        return 0.60 * blend((t - 0.24) / 0.36), 0.0, 0.0
    if name in PULSE:
        s = name[-1]
        gas, b, h = input_at("drive36_L" if s == "L" else "drive32_R", t)
        off = 1.92 + int(name[5:8]) * 0.01
        return gas * (1 - blend((t - off) / 0.12)), b, h
    if name in LONG:
        return input_at("drive" + name[4:], t)
    op = name[:-2]
    s = 1 if name.endswith("_L") else -1
    if op.startswith("edge"):
        u = blend((t - 0.24) / 1.44)
        h = 28 * u
        gas = 0.014 + 0.0001 * min(h, 20) ** 2 + 0.00325 * max(0, h - 20)
        brake = 0.0
        if op in ("edgelift", "edgebrake", "edgebrush"):
            gas *= 1 - blend((t - 2.70) / 0.12)
        if op in ("edgebrake", "edgebrush"):
            brake = (0.15 if op == "edgebrake" else 0.05) * blend((t - 2.82) / 0.24)
        if op == "edgepower":
            gas += (0.26 - gas) * blend((t - 2.70) / 0.36)
        return gas, brake, s * h
    if op == "ramp":
        u = max(0, min(1, (t - 0.36) / 5.40))
        h = 48 * u
        # Small maintenance pedal from a common schedule, no speed feedback.
        pedal = 0.014 + 0.0001 * min(h, 20) ** 2 + 0.00265 * max(0, h - 20)
        return pedal, 0.0, s * h
    if op == "dwell":
        # One 0.7 Hz cycle. Hold the opposite peak for 500 ms.
        u = max(0, t - 0.36)
        tau = 0.75 / 0.7
        phase = min(1.0, 0.7 * (min(u, tau) + max(0, u - tau - 0.5)))
        return 0.038, 0.0, s * 20 * sin(2 * pi * phase)
    if op == "release":
        h = s * 16 * blend((t - 0.24) / 0.72)
        return 0.036 + 0.22 * blend((t - 1.20) / 0.3) - 0.256 * blend((t - 1.95) / 0.12), 0.0, h
    h = s * 18 * blend((t - 0.24) / 0.78)
    phase = blend((t - 1.92) / 0.36)
    if op == "corner":
        return 0.048, 0.0, h
    if op.startswith("drive"):
        return 0.048 + (float(op[5:]) / 100 - 0.048) * phase, 0.0, h
    if op.startswith("brk"):
        return 0.048 * (1 - blend((t - 1.92) / 0.06)), float(op[3:]) / 100 * blend((t - 1.98) / 0.30), h
    raise ValueError(name)


def ordinary():
    return [f"{op}_{side}" for op in MODES for side in ("L", "R")]


def scenarios():
    return CORE + ordinary() + EXTRA + REFINE + EXTEND + FINE + PULSE


def jobs(groups):
    tasks = []
    for g in groups:
        if g.startswith("curve"):
            v = int(g[5:])
            for i in range(len(H[v]) // 3):
                for s in [1, -1]:
                    tasks.append(
                        ("hold", (f"curve_{v}_{s}_{i}", v, [s * x for x in H[v][3 * i : 3 * i + 3]]))
                    )
        elif g in ("stock", "other", "input", "extra", "refine", "extend", "long", "fine", "pulse"):
            if g == "pulse":
                names = PULSE
            if g == "fine":
                names = FINE
            if g == "long":
                names = LONG
            if g == "extend":
                names = EXTEND
            if g == "extra":
                names = EXTRA
            if g == "refine":
                names = REFINE
            if g == "stock":
                names = CORE
            if g == "other":
                names = ordinary()
            if g == "input":
                names = scenarios()
            tasks.extend(("dynamic", (n, n)) for n in names)
        elif g == "repeat":
            tasks.extend(("dynamic", ("repeat_" + n, n)) for n in BASE)
        elif g in ("verify1", "verify2"):
            tasks.extend(("dynamic", (g + "_" + n, n)) for n in VERIFY)
        elif g == "off":
            tasks.extend(("dynamic", ("off_" + n, n, 0)) for n in BASE)
        elif g == "mirror":
            tasks.extend(("dynamic", ("mirror_" + n, n, 1, 1)) for n in SYMM)
        elif g in ("mirrorhold", "reversehold", "offhold"):
            for s in [1, -1]:
                for i, group in enumerate(([23, 27, 30], [31, 32, 33], [35, 36, 37], [39, 42, 48])):
                    h = [s * x for x in (list(reversed(group)) if g == "reversehold" else group)]
                    tasks.append(
                        ("hold", (f"{g}_16_{s}_{i}", 16, h, int(g != "offhold"), int(g == "mirrorhold")))
                    )
        elif g.startswith("custom="):
            tasks.extend(("dynamic", (n, n)) for n in g[7:].split(","))
        else:
            raise ValueError(g)
    return tasks
