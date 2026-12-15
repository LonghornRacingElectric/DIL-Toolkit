"""Isolated measurement of lane following and the two steady reference variants."""

from dynamic import *
from refresh import refresh
from score import folder, at, static, get, INPUT, RESULT, corners, bob, compare
import holds, assemble


def instrument():
    init = read()
    assert init["driver"] and not init["clean"]
    shutdown()
    init["driver"] = False
    dump(SESSION, init)
    refresh()
    p = DEST / "data/script.lua"
    text = p.read_text(encoding="utf8")
    assert (
        text.startswith(assemble.make().strip())
        and text.count("local function logFrame") == 1
    )
    extra = ROOT / "checks/guidance.lua"
    text = text.replace(
        "local function logFrame",
        extra.read_text(encoding="utf8") + "\nlocal function logFrame",
    )
    text = text.replace(
        "  run(dt)\n  driverOriginal(dt)",
        "  run(dt)\n  if ok then supplemental(sh.x,dt) end\n  driverOriginal(dt)",
    )
    assert "if ok then supplemental" in text
    put(p, text)
    launch()


def setup(tag):
    l = ready()
    out = folder(tag)
    out.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((folder("final") / "manifest.json").read_text())
    assert manifest["driver_script"] == sha(CAR / "data/script.lua")
    manifest.update(
        lab_script=sha(DEST / "data/script.lua"),
        procedure="Lane steering feedback or equal-torque zero-aligning-moment sensitivity. Neither test rig ships with the car.",
    )
    for entry in ["checks/extra.py", "checks/guidance.lua", "tools/lane.py"]:
        manifest["sources"][entry] = sha(ROOT / entry)
    if (out / "manifest.json").exists():
        assert manifest == json.loads((out / "manifest.json").read_text())
    dump(out / "manifest.json", manifest)
    return l, out


def lane(tag):
    lab, dst = setup(tag)
    for name in ["accel", "fast"]:
        path = dst / ("lane_" + name + ".npz")
        if path.exists():
            continue
        seq, pre, params = prep(name)
        reset(lab)
        params[7] = 1
        assert abs(lab.latest()[16]) < 0.001 and abs(lab.latest()[31]) < 0.0001
        x = run(None, seq, lab, 4, params, brake=0.31)
        assert (
            (x[pre:, 38] == 1).all()
            and (x[pre:, 39] == 0).all()
            and (x[pre:, 14] == 0).all()
        )
        data = table(x, pre)
        assert (
            abs(data.gas - seq[pre:, 0]).max() < 1e-5 and abs(data.hand_deg).max() < 10
        )
        assert abs(data.hand_deg).max() > 0.1
        data.to_csv(dst / ("lane_" + name + ".csv"), index=False, float_format="%.9g")
        np.savez_compressed(path, x=x, pre=pre)
        print(
            name,
            "guided 75m",
            at(data, "s_m", 75),
            "max hand",
            data.hand_deg.abs().max(),
            "max y",
            data.y_m.abs().max(),
            flush=True,
        )
    lab.p[33] = 0
    reset(lab)


def ablation(tag):
    lab, dst = setup(tag)
    rows = []
    for n, (v, h) in enumerate(holds.BATCHES):
        name = "simple_%02d" % n
        path = dst / (name + ".npz")
        if path.exists():
            f = np.load(path)
            z = holds.extract(f["x"], v, h, float(f["delay"]), float(f["period"]))
        else:
            # Re-use hold timings and extraction, selecting test id 2.
            reset(lab)
            delay = max(3.05, 1.45 + v / 6.45)
            period = 3.085
            series_seconds = delay + len(h) * period
            cmd = series((series_seconds, 0, 0, 0))
            x = run(None, cmd, lab, mode=3, params=[v, *h, delay, period, 0.56, 2, 1])
            assert np.isfinite(x).all() and (x[-40:, 38] == 1).all()
            assert (x[-40:, [69, 99, 129, 159]] == 0).all()
            np.savez_compressed(path, x=x, v=v, hand=h, delay=delay, period=period)
            z = holds.extract(x, v, h, delay, period)
        print(name, [round(x["lat_g"], 4) for x in z], flush=True)
        rows += z
    pd.DataFrame(rows).to_csv(dst / "simple.csv", index=False, float_format="%.10g")
    lab.p[33] = 0
    reset(lab)


def score_extra(tag):
    dst = folder(tag)
    out = RESULT / "scores"
    metrics = []
    for name in ["lane_accel", "lane_fast"]:
        r = bob(name)
        x = get(dst / (name + ".csv"))
        d = compare(x, r, name, check=False)
        assert d["gas_max_input_error"] < 1e-5 and d["brake_max_input_error"] < 1e-6
        assert np.all(np.diff(x.frame) == 1)
        for k, c in [("AC", x), ("BobSim", r)]:
            zone = c[c.s_m <= 75]
            d[k + "_max_hand_deg"] = zone.hand_deg.abs().max()
            d[k + "_max_lateral_m"] = zone.y_m.abs().max()
            d[k + "_speed75_kph"] = 3.6 * at(c, "s_m", 75, "speed_mps")
            d[k + "_max_slip_to75"] = np.max(np.abs(corners(zone, "kappa")))
        print(
            name,
            {
                key: round(float(v), 5)
                for key, v in d.items()
                if any(
                    t in key for t in ["75_", "max_lateral", "max_hand", "hand_deg_rms"]
                )
            },
        )
        metrics.append(d)
    pd.DataFrame(metrics).to_csv(out / "lane.csv", index=False, float_format="%.10g")
    if (dst / "simple.csv").exists():
        x = (
            get(dst / "simple.csv")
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
        q = static(x, r)
        # The bare CSV includes the potential MF moment as a diagnostic only.
        # Force-only equations do not apply this output to the virtual car.
        assert abs(corners(x, "Mz_Nm")).max() < 1e-7
        del q["Mz_Nm"]
        print("Force-only steady check", q["lat_g"], q["Fz_N"])
        dump(out / "forces_only.json", q)
        pairs = pd.concat([r.add_prefix("BobSim_"), x.add_prefix("AC_")], axis=1)
        pairs.rename(
            columns={f"BobSim_{c}_Mz_Nm": f"BobSim_{c}_unused_Mz_Nm" for c in axles},
            inplace=True,
        )
        pairs.to_csv(out / "forces_only.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    for s in sys.argv[1:]:
        if s == "start":
            instrument()
        elif s == "lane":
            lane("additional")
        elif s == "ablation":
            ablation("additional")
        elif s == "score":
            score_extra("additional")
        else:
            raise ValueError(s)
