"""Independent cross-checks on the serialized data, including event and alignment identities."""

import json, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from samples import AC, BOB, CAR, RESULT, DATA, STEER, LR, OPEN
from experiment import scenarios, LONG, input_at, BASE, VERIFY, SYMM, PULSE, jobs
from circles import targets, tasks


def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()


def main():
    assert __debug__
    names = scenarios() + LONG
    assert len(set(names)) == len(names)
    assert {f.stem for f in DATA.glob("*.csv")} == set(names)
    load = lambda name: pd.read_csv(RESULT / (name + ".csv"))
    q = load("errors").set_index("case")
    o = load("synchronization").set_index("case")
    assert set(q.index) == set(names) == set(o.index)
    ac_tasks = jobs(
        [
            "curve10",
            "curve16",
            "curve22",
            "input",
            "long",
            "repeat",
            "verify1",
            "verify2",
            "mirror",
            "mirrorhold",
            "reversehold",
            "off",
            "offhold",
        ]
    )
    expected = [spec[0] for op, spec in ac_tasks + tasks("pilot") + tasks("confirm") + tasks("adjust")]
    actual = sorted(AC.glob("*.npz"))
    assert len(expected) == len(set(expected)) and {v.stem for v in actual} == set(expected), (
        len(expected),
        len(actual),
    )
    assert not list(AC.glob("*.part"))
    assert len(list((BOB / "maneuvers").glob("*.csv"))) == len(names)
    assert len(load("steady")) == 288 and len(load("limits")) == 12
    assert len(load("circles")) == 2 * len(targets())
    assert len(load("integrator")) == len(list((BOB / "independent/maneuvers").glob("*.csv")))
    assert len(load("repeats")) == len(BASE) + 2 * len(VERIFY)
    assert len(load("power_lift")) == 2 * len(PULSE)
    paired = load("rotation_pairs")
    right = paired[(paired.side == -1) & (paired.both_timed == 1)]
    assert len(right) == 6 and paired[paired.side == 1].both_timed.sum() == 1
    assert (right.filter(regex="delay_ms$") > 0).all().all()
    assert set(right.pedal_pct) == {30.5, 31, 31.5, 32, 34, 35}
    moments = load("yaw_moments")
    for key in ["total_Nms", "rear_split_Nms", "front_lateral_Nms", "rear_lateral_Nms"]:
        piv = moments.pivot(index=["case", "mark"], columns="model", values=key)
        assert (piv.AC - piv.BobSim - piv["AC - BobSim"]).abs().max() < 1.0e-5
    comp = moments[(moments["model"] == "AC - BobSim") & (moments.mark == "confirmed")]
    assert (comp.total_Nms < 0).all() and (comp.rear_split_Nms < 0).all()
    assert len(load("rotation_controls")) > 0 and len(load("control_peaks")) == 16
    assert len(load("mirror_events")) == 2 * sum(n.startswith("drive") for n in SYMM)
    assert (o.max_command_deg < 2e-4).all() and o.max_time_error_s.max() < 1e-7
    assert o.entry_delta_mps.abs().max() < 0.05
    sync_max = 0
    sse_max = 0
    for n in names:
        a = pd.read_csv(DATA / (n + ".csv"))
        assert np.isfinite(a.values).all(), n
        u = a[a.scored == 1]
        assert a.scored.is_monotonic_decreasing and len(u) == int(q.loc[n].ticks) > 0
        assert abs(u.time_s.iloc[-1] - q.loc[n].last_s) < 1.0e-8
        assert np.max(abs(a.time_s - np.arange(len(a)) * 0.006)) < 1.0e-8
        expected_commands = np.array([input_at(n, t) for t in a.time_s])
        invalid = np.zeros(len(a), dtype=bool)
        for model in ["bob_", "ac_"]:
            assert all((model + key) in a for key in OPEN if key != "time_s")
            errors = np.abs(a[[model + k for k in ["gas", "brake", "hand_deg"]]] - expected_commands).max(
                axis=0
            )
            assert (errors.values < [1e-6, 1e-6, 2e-4]).all(), n
            invalid |= (abs(a[model + "beta_deg"]) >= 8).to_numpy()
            for corner in ("FL", "FR", "RL", "RR"):
                k = a[model + corner + "_kappa"].values
                invalid |= (k < -0.35) | (k > 0.25) | (abs(a[model + corner + "_alpha_deg"].values) > 12.25)
            assert abs(a[model + "yaw_rps"] * 180 / np.pi - a[model + "yaw_dps"]).max() < 1.0e-5
        assert not np.any(invalid[: len(u)]) and (len(a) == len(u) or invalid[len(u)]), n
        for col in ["speed_mps", "yaw_dps", "beta_deg", "lat_g", "roll_deg"]:
            err = u["ac_" + col] - u["bob_" + col]
            residual = abs(np.sqrt(np.mean(err**2)) - q.loc[n][col + "_rms"])
            assert residual < 1e-6, (n, col, residual)
            sse_max = max(sse_max, residual)
        assert (
            abs(
                np.hypot(u.ac_minus_bob_left_m.iloc[-1], u.ac_minus_bob_along_m.iloc[-1])
                - q.loc[n].position_end_m
            )
            < 2.0e-6
        )
        sync_max = max(sync_max, len(u))
    steady = load("steady")
    assert np.max(abs(steady.speed_mps * steady.yaw_rps / 9.80665 - steady.lat_g)) < 3e-6
    assert (
        np.max(
            abs(
                steady.hand_deg / STEER
                - np.degrees(LR * steady.yaw_rps / steady.speed_mps)
                - steady.excess_deg
            )
        )
        < 2.0e-6
    )
    r = load("limit_reserve")
    assert r.front_pct_peak.min() > 99 and r.rear_pct_peak.max() < 90
    assert (
        load("steady_reserve")[["front_replay_minus_log_N", "rear_replay_minus_log_N"]].abs().max().max()
        < 0.5
    )
    assert (load("limits").Fz_out > 0).all()
    assert (load("gradients")[["K_deg_per_g", "wheel_K_deg_per_g", "atan_K_deg_per_g"]] > 0).all().all()
    assert (load("relative_gradients").K_deg_per_g > 0).all()
    assert load("rotation").query("hit==1").confirm_yaw_ratio.min() > 1
    assert load("rotation").query("hit==1").confirm_rear_minus_front_deg.min() > 0
    assert load("events").query("hit5==1").out_rate5_dps.min() > 0
    assert load("events").query("hit5==1").yaw5_above_hold_pct.min() > 0
    assert (load("thresholds").query("degrees==5").monotone_tested == 1).all()
    with (AC / "manifest.json").open() as fp:
        m = json.load(fp)
    assert all(sha(CAR / k) == v for k, v in m["sources"].items())
    assert (
        sha(CAR / "out/assettocorsa/content/cars/lhre_benjamin27_r20/data/script.lua") == m["driver_script"]
    )
    assert all(
        sha(CAR / "out/assettocorsa" / key) == sig
        for key, sig in json.loads((CAR / "out/manifest.json").read_text()).items()
    )
    details = dict(
        ac_recordings=len(actual),
        bob_steady_count=len(load("dense_bob")),
        matched_steering_points=len(steady) // 2,
        confirmed_circle_pairs=len(load("circles")) // 2,
        open_loop_pairs=len(names),
        ac_ticks_after_entry=int(o.ac_frames.sum()),
        normalized_samples=int(o.aligned_frames.sum()),
        scored_samples=int(o.scored_frames.sum()),
        paired_seconds=float(o.score_end_s.sum()),
        max_recomputed_RMS_residual=float(sse_max),
        max_entry_difference_mps=float(o.entry_delta_mps.abs().max()),
        max_driver_hand_error_deg=float(o.max_command_deg.max()),
        max_pedal_error=float(o[["max_gas_error", "max_brake_error"]].max().max()),
        max_clock_error_s=float(o.max_time_error_s.max()),
        repeated_runs=len(load("repeats")),
        integrator_checks=len(load("integrator")),
        eligible_numerical_outcomes=int(load("integrator").same_5deg_result.count()),
        eligible_repeat_outcomes=int(load("repeats").same_5deg_result.count()),
        right_power_delay_ms=[float(right.delay_ms.min()), float(right.delay_ms.max())],
        confirmed_moment_pairs=len(comp),
        ac_release_files=len(json.loads((CAR / "out/manifest.json").read_text())),
        protocol="Common 6 ms clock. Each simulator uses its own valid event horizon for warnings and rotation.",
    )
    (RESULT / "audit.json").write_text(json.dumps(details, indent=2, allow_nan=False) + "\n")
    print(json.dumps(details, indent=2))


if __name__ == "__main__":
    main()
