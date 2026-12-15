"""Run repeatable open-loop trials. The pre-roll speed controller disconnects at t = 0."""

from drive import *
from scenes import SCENES, command
import pandas as pd


def prep(name, practice=False):
    v, duration = SCENES[name]
    pre = round((0.54 if not v else 2.5 + v / 6.65) / 0.003)
    n = round(duration / 0.003) + 5
    seq = np.zeros((pre + n, 5))
    seq[:, 3:] = [1, 2]
    if not v:
        seq[:pre, 1] = 0.12
    for j in range(n):
        a, b, h = command(name, 0.003 * j)
        seq[j + pre, :3] = [a, b, -h / 120]
    return seq, pre, [v, 0, 0, 0, 0.003 * pre, 1, 1, 0, 2 if practice else 1]


def table(x, pre):
    y = x[pre:]
    rows = frames(y)
    rows["beta_deg"] = np.rad2deg(np.arctan2(y[:, 19], np.maximum(0.2, y[:, 21])))
    rows["time_s"] = np.arange(len(y)) * 0.003
    rows["frame"] = y[:, 0].astype(int)
    rows["practice"] = y[:, 39]
    rows["correlation"] = y[:, 38]
    rows["rack_demand_deg"] = -120 * y[:, 37]
    rows["s_m"] = (y[:, 16:19] - y[0, 16:19]) @ y[0, 31:34]
    rows["y_m"] = (y[:, 16:19] - y[0, 16:19]) @ y[0, 34:37]
    rows["heading_rad"] = np.unwrap(np.arctan2(y[:, 31], y[:, 33]))
    rows["heading_rad"] -= rows["heading_rad"][0]
    for k, label in [(19, "lat_g"), (21, "acc_g")]:
        # Velocities are reported in the changing body frame.
        u = y[:, 19:22]
        world = u[:, 0, None] * y[:, 34:37] + u[:, 1, None] * y[:, 28:31] + u[:, 2, None] * y[:, 31:34]
        rows[label] = dot(np.gradient(world, 0.003, axis=0), y[:, 34:37] if k == 19 else y[:, 31:34]) / G
    return pd.DataFrame(rows)


def run_case(run_id, name, lab=None, save_raw=False, practice=False, paired=False, matching=True):
    seq, pre, params = prep(name, practice)
    if lab is None:
        lab = ready()
    # Reset each attempt. A spinning car can pass through zero body speed
    # with the rear wheels still rotating, so a fixed brake dwell is insufficient.
    reset(lab)
    first = lab.latest()
    assert abs(first[8]) < 0.06 and max(abs(first[[40, 70, 100, 130]])) < 0.2, first[:28]
    lab.p[35] = 0 if matching else 1
    lab.p[36] = 1 if paired else 0
    x = run(None, seq, lab, 4, params, brake=0.31)
    assert np.allclose(x[pre:, 14], float(paired)) and np.allclose(x[pre:, 38], float(matching))
    a = table(x, pre)
    a["paired"] = x[pre:, 14]
    path = ROOT / "results/runs" / run_id
    path.mkdir(parents=True, exist_ok=True)
    a.to_csv(path / (name + ".csv"), index=False, float_format="%.9g")
    if save_raw:
        np.savez_compressed(path / (name + ".npz"), x=x, pre=pre)
    print(
        name,
        "map",
        a.practice.mean(),
        "V",
        round(a.speed_mps.iloc[0], 4),
        round(a.speed_mps.iloc[-1], 3),
        "max r",
        round(a.yaw_rps.abs().max(), 4),
        "roll",
        round(a.roll_deg.abs().max(), 4),
        "K",
        round(a.RL_kappa.abs().max(), 4),
        "max steer error",
        round(max(abs(seq[pre:, 2] * 120 + a.hand_deg)), 5),
        flush=True,
    )
    assert abs(a.speed_mps.iloc[0] - SCENES[name][0]) < 0.05, "Pre-roll failed to reach the entry speed"
    assert np.max(abs(a.practice - float(practice))) < 0.01
    assert max(abs(seq[pre:, 2] * 120 + a.hand_deg)) < 0.002
    return a


if __name__ == "__main__":
    for label in sys.argv[2:]:
        run_case(
            sys.argv[1],
            label.lstrip("+~-"),
            practice="+" in label,
            paired="~" in label,
            matching="-" not in label,
            save_raw=True,
        )
