"""Closed speed / open handwheel. Report only the last 680 ms of each plateau."""

from drive import *
import pandas as pd
from pathlib import Path

BATCHES = [
    (16, [6, 12, 18]),
    (16, [-6, -12, -18]),
    (16, [16, -16, 0]),
    (12, [12, 22, 29]),
    (12, [-12, -22, -29]),
    (9.5, [22, 39, 45]),
    (9.5, [-22, -39, -45]),
]


def one(lab, dst, name, v, h, correlation=True):
    reset(lab)
    p = lab.p
    # Hold the fixed speed long enough before making a steering input.
    delay = max(3.05, 1.45 + v / 6.45)
    period = 3.085 if len(h) > 1 else 3.67
    angles = h + [h[-1]] * (3 - len(h))
    series_seconds = delay + len(h) * period
    cmd = series((series_seconds, 0, 0, 0))
    p[35] = 0 if correlation else 1
    data = run(None, cmd, lab, mode=3, params=[v, *angles, delay, period, 0.56, 0, 1])
    assert np.isfinite(data).all() and abs(data[-1, 38] - float(correlation)) < 0.001 and data[-1, 39] == 0
    np.savez_compressed(dst / (name + ".npz"), x=data, v=v, hand=h, delay=delay, period=period)
    out = extract(data, v, h, delay, period)
    print(
        name,
        " ".join("%.3fg" % r["lat_g"] for r in out),
        "max speed error %.4f" % max(abs(r["speed_mps"] - v) for r in out),
        flush=True,
    )
    return out


def extract(x, v, h, delay, period):
    out = []
    for a, r in zip(h, list(report(x, delay, period))[: len(h) + 1][1:]):
        r.update(target_speed_mps=float(v), target_hand_deg=float(a))
        assert abs(a - r["hand_deg"]) < 0.0002
        out.append(r)
    return out


def main(tag, group):
    dst = ROOT / "results/runs" / tag
    dst.mkdir(exist_ok=True, parents=True)
    disk = group.startswith("circle")
    cases = BATCHES
    if disk:
        ref = pd.read_csv(ROOT / "inputs/circles.csv")
        cases = [(r.speed_mps, [r.hand_deg]) for _, r in ref.iterrows() if r.residual < 1e-6]
    if group == "off":
        cases = BATCHES
    rows = []
    lab = None
    for i, (v, h) in enumerate(cases):
        name = group + "_%02d" % i
        file = dst / (name + ".npz")
        if file.exists():
            target = np.load(file)
            assert np.allclose(target["hand"], h) and np.isclose(target["v"], v)
            out = extract(target["x"], v, h, float(target["delay"]), float(target["period"]))
        else:
            if lab is None:
                lab = ready()
            out = one(lab, dst, name, v, h, group != "off")
        for row in out:
            row["source"] = name
        rows.extend(out)
        pd.DataFrame(rows).to_csv(dst / (group + ".csv"), index=False, float_format="%.10g")
    if lab is not None:
        reset(lab)


if __name__ == "__main__":
    for group in sys.argv[2:]:
        main(sys.argv[1], group)
