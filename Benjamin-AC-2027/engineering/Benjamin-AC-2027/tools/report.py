"""Publish a self-contained, offline engineering trace viewer, plus concise CSV summaries."""

from score import *

LANE_TESTS = ["lane_accel", "lane_fast"]
import base64

LABELS = {
    "cones": "15 m slalom timing • new test",
    "chirp": "Steering frequency sweep • new test",
    "transfer": "Brake, change direction, drive • new test",
    "lane_accel": "65% ramp • lane following",
    "lane_fast": "70% ramp • lane following",
    "accel": "65% ramp • centered wheel",
    "fast": "70% ramp • centered wheel",
    "pull": "54% launch ramp",
    "step": "12° handwheel step",
    "slalom": "14° slalom • 0.78 Hz",
    "weave": "6° weave • 1.27 Hz",
    "brake": "31% straight braking",
    "trail": "Trail braking",
    "exit": "Power out of a turn",
    "chicane": "Right–left chicane",
    "hairpin": "Braking into a hairpin",
    "coast": "Coast at 24 m/s",
    "stop": "Low-speed braking",
    "lock": "Front lock • outside fit",
    "wide": "Instant full throttle • outside fit",
    "launch": "73.5% ramp • outside fit",
    "compliance": "Chassis pulses at rest",
}
FIELDS = [
    "time_s",
    "speed_mps",
    "yaw_rps",
    "beta_deg",
    "pitch_deg",
    "roll_deg",
    "lat_g",
    "acc_g",
    "rpm",
    "torque_Nm",
    "s_m",
    "y_m",
    "hand_deg",
    "gas",
    "brake",
    "heading_rad",
]
for a in AX:
    FIELDS += [
        a + "_" + f
        for f in (
            "Fz_N",
            "Fx_N",
            "Fy_N",
            "Mz_Nm",
            "alpha_deg",
            "kappa",
            "jounce_mm",
            "camber_deg",
            "heading_deg",
            "omega",
        )
    ]
FIELDS += ["heave_mm"]


def series(df):
    def f(k):
        v = df[k].to_numpy(dtype=float)
        assert np.isfinite(v).all()
        digits = (
            6
            if k.endswith(("rps", "kappa", "rad"))
            else 3
            if k.endswith(("_N", "rpm"))
            else 5
        )
        return v.round(digits).tolist()

    return {k: f(k) for k in FIELDS if k in df}


def to_data(label="final"):
    traces = {}
    for name in DYNAMIC + LANE_TESTS:
        r = bob(name)
        one = {"r": series(r)}
        try:
            one["direct"] = series(bob(name, "direct"))
        except FileNotFoundError:
            pass
        if name in STARTS:
            one["original"] = series(bob(name, "original"))
        for key, suffix in [("x", ""), ("raw", "_raw"), ("mirror", "_mirror")]:
            if name in LANE_TESTS and suffix:
                continue
            try:
                f = ac("additional" if name in LANE_TESTS else label + suffix, name)
            except FileNotFoundError:
                if key == "x":
                    raise
                continue
            x = at_reference(f, r)
            one[key] = series(x)
            one[key + "_events"] = dict(
                t75=at(f, "s_m", 75),
                t100=at(f, "speed_mps", 100 / 3.6),
                y75=at(f, "s_m", 75, "y_m"),
            )
        for key in ["r", "direct", "original"]:
            if key not in one:
                continue
            b = r if key == "r" else bob(name, key)
            one[key + "_events"] = dict(
                t75=at(b, "s_m", 75),
                t100=at(b, "speed_mps", 100 / 3.6),
                y75=at(b, "s_m", 75, "y_m"),
            )
        traces[name] = one
    a = ac(label, "compliance")
    r = get(INPUT / "compliance.csv")
    traces["compliance"] = {"x": series(a), "r": series(r)}
    kpi = json.loads((RESULT / "scores/steady.json").read_text())
    static_cases = {}
    for group in ["turns", "circle", "off"]:
        x, r = trim_data(label, group)
        valid_range = valid(x, r)
        entry = []
        for j in range(len(x)):
            a = x.iloc[j]
            b = r.iloc[j]
            entry.append(
                [
                    float(b.speed_mps),
                    float(b.hand_deg),
                    float(b.lat_g),
                    float(a.lat_g),
                    float(a.roll_deg - b.roll_deg),
                    float(a.beta_deg - b.beta_deg),
                    float(np.mean(abs(corners(x, "Fz_N")[j] - corners(r, "Fz_N")[j]))),
                    float(
                        min(corners(x, "Fz_N")[j].min(), corners(r, "Fz_N")[j].min())
                    ),
                    bool(valid_range[j]),
                    float(b.radius_m),
                ]
            )
        static_cases[group] = entry
    kpi["simple"] = json.loads((RESULT / "scores/forces_only.json").read_text())
    for group, key in [("simple", "additional"), ("sensitivity", label)]:
        x = (
            ac(key, "simple" if group == "simple" else "turns")
            .query("target_hand_deg != 0")
            .sort_values(["target_speed_mps", "target_hand_deg"])
            .reset_index(drop=True)
        )
        r = (
            get(INPUT / "turns_bare.csv")
            .sort_values(["speed_mps", "hand_deg"])
            .reset_index(drop=True)
        )
        assert abs(x.hand_deg - r.hand_deg).max() < 1e-5
        valid_range = valid(x, r)
        entry = []
        for j in range(len(x)):
            a = x.iloc[j]
            b = r.iloc[j]
            entry.append(
                [
                    float(b.speed_mps),
                    float(b.hand_deg),
                    float(b.lat_g),
                    float(a.lat_g),
                    float(a.roll_deg - b.roll_deg),
                    float(a.beta_deg - b.beta_deg),
                    float(np.mean(abs(corners(x, "Fz_N")[j] - corners(r, "Fz_N")[j]))),
                    float(
                        min(corners(x, "Fz_N")[j].min(), corners(r, "Fz_N")[j].min())
                    ),
                    bool(valid_range[j]),
                    float(b.radius_m),
                ]
            )
        static_cases[group] = entry
    tires = {}
    from lupa import luajit21

    script = (CAR / "data/script.lua").read_text(encoding="utf8")
    rt = luajit21.LuaRuntime().execute(
        script[: script.index("local ph=ac.accessCarPhysics()")] + "\nreturn r20"
    )
    force = rt["force"]
    for (load, gamma), grid in get(INPUT / "r20.csv").groupby(["N", "gamma_deg"]):
        out = []
        for tup in grid.itertuples():
            a = tup.alpha_deg
            k = tup.kappa
            fx, fy, _, _, mz = force(
                float(load), math.radians(a), k, math.radians(gamma), 10
            )
            out.append(
                [
                    float(a),
                    float(k),
                    round(fx, 6),
                    round(fy, 6),
                    round(mz, 6),
                    tup.Fx,
                    tup.Fy,
                    tup.Mz,
                ]
            )
        tires[f"{load:g}/{gamma:g}"] = out
    columns = [
        "name",
        "category",
        "speed_mps_rms",
        "yaw_rps_rms",
        "roll_deg_rms",
        "beta_deg_rms",
        "Fz_N_rms",
        "AC_min_Fz_N",
        "AC_max_Fz_N",
        "AC_excess_slip_share",
        "BobSim_excess_slip_share",
    ]
    scores = pd.concat(
        [
            get(RESULT / "scores/default_transient.csv")[columns],
            get(RESULT / "scores/lane.csv")[columns],
        ],
        ignore_index=True,
    )
    top = get(RESULT / "scores/delivery.csv")
    scores.to_csv(RESULT / "scores/summary.csv", index=False)
    det = get(folder(label) / "threshold.csv")
    conv = get(INPUT / "refinement/summary.csv").query(
        "scene == 'accel' and mesh == 41"
    )
    assert list(conv.step_ms) == [1, 0.5, 0.25, 0.125]
    return dict(
        convergence=json.loads(conv.to_json(orient="records")),
        contact=json.loads((RESULT / "scores/contact.json").read_text()),
        names=LABELS,
        runs=traces,
        steady=static_cases,
        summary=kpi,
        tires=tires,
        stress=STRESS,
        hold=HOLDOUT,
        edges=json.loads(det.to_json(orient="records")),
        scores=json.loads(scores.to_json(orient="records")),
        pairs=int(top.delivered_pairs.sum()),
        worst=float(top.peak_force_error_N.max()),
        tire_test=json.loads((RESULT / "kernel_check.json").read_text())[
            "component_tests"
        ][0],
    )


def main():
    data = to_data()

    def uri(path):
        return base64.b64encode(path.read_bytes()).decode()

    text = (
        (SRC / "report.html.in")
        .read_text("utf8")
        .replace(
            "%%DATA%%",
            json.dumps(
                data, separators=(",", ":"), ensure_ascii=False, allow_nan=False
            ),
        )
    )
    text = text.replace("%%PREVIEW%%", uri(ROOT / "assets/preview.jpg")).replace(
        "%%AUDIO%%", uri(ROOT / "docs/Benjamin-EV.wav")
    )
    assert "%%" not in text
    path = ROOT / "docs/Validation.html"
    put(path, text)
    print(path.name, round(path.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
