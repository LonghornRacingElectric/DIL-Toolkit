"""Compare reported AC forces with the independent MF evaluator at each logged state.
Input timing is 3 ms. Force delivery is read on the next tick and the moment is
the R20 request on the current tick. The logged longitudinal slip is a mean over
24 substeps. The independent evaluator gets that mean once.
"""

from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import ROOT, INPUT, RESULT, P, sha, dump
from score import DYNAMIC, EXTRAS, STRESS, rms


def aggregate(test, segment, frame):
    result = dict(name=test, group=segment, n=len(frame))
    for label in ("Fx_N", "Fy_N", "Mz_Nm"):
        x = frame["AC_" + label].to_numpy()
        baseline = frame["R20_" + label].to_numpy()
        delta = x - baseline
        if len(x):
            result.update(
                {
                    label + "_RMS": rms(delta),
                    label + "_reference_RMS": rms(baseline),
                    label + "_MAE": float(abs(delta).mean()),
                    label + "_p99": float(np.quantile(abs(delta), 0.99)),
                    label + "_worst": float(abs(delta).max()),
                }
            )
    return result


def main():
    meta = json.loads((INPUT / "contact_sources.json").read_text())
    source = json.loads((INPUT / "source.json").read_text())
    assert sha(ROOT / "tools/contact_targets.py") == meta["method"]
    assert (
        meta["image"] == source["image"]
        and meta["evaluator"] == source["sources"]["tire.py"]
    )
    assert sha(INPUT / "contact_targets.npz") == meta["npz"]
    dfs = []
    with np.load(INPUT / "contact_targets.npz", allow_pickle=False) as predicted:
        assert set(predicted.files) == set(DYNAMIC + EXTRAS)
        for name in DYNAMIC + EXTRAS:
            file = RESULT / "runs/final" / (name + ".npz")
            assert sha(file) == meta["inputs"][file.name]
            with np.load(file, allow_pickle=False) as z:
                a = z["x"][int(z["pre"]) :].astype(float)
            assert np.all(np.diff(a[:, 0]) == 1)
            w = a[:, 40:].reshape(-1, 4, 30)
            tp = w[:-1].reshape(-1, 30)
            tq = w[1:].reshape(-1, 30)
            truth = predicted[name].reshape(-1, 3)
            assert np.array_equal(tp[:, 10:12], tq[:, 4:6])
            assert np.all(tp[:, 2] == 1)
            gamma = np.arcsin(tp[:, 19])
            f, alpha, kappa = tp[:, 3], tp[:, 27], tp[:, 28]
            speed = np.hypot(tp[:, 21], tp[:, 23])
            covered = (
                (f >= P["FZMIN"])
                & (f <= P["FZMAX"])
                & (alpha >= P["ALPMIN"])
                & (alpha <= P["ALPMAX"])
                & (kappa >= P["KPUMIN"])
                & (kappa <= P["KPUMAX"])
            )
            groups = np.select(
                [speed < 3, ~covered, (gamma < P["CAMMIN"]) | (gamma > P["CAMMAX"])],
                ["below_3_mps", "outside_load_or_slip", "outside_inclination_only"],
                default="declared_domain",
            )
            dfs.append(
                pd.DataFrame(
                    dict(
                        name=name,
                        group=groups,
                        tick=np.arange(len(tp)) // 4,
                        wheel=np.tile(["FL", "FR", "RL", "RR"], len(a) - 1),
                        speed_mps=speed,
                        Fz_N=f,
                        gamma_deg=np.degrees(gamma),
                        alpha_deg=np.degrees(alpha),
                        kappa=kappa,
                        AC_Fx_N=-tq[:, 4],
                        AC_Fy_N=tq[:, 5],
                        AC_Mz_Nm=tp[:, 29],
                        R20_Fx_N=truth[:, 0],
                        R20_Fy_N=truth[:, 1],
                        R20_Mz_Nm=truth[:, 2],
                    )
                )
            )
    df = pd.concat(dfs, ignore_index=True)
    assert len(df) == meta["wheel_pairs"] == 108368
    out = RESULT / "scores"
    sections = []
    worst = []
    for (s, t), group in df.groupby(["name", "group"]):
        sections.append(aggregate(s, t, group))
        for key in ("Fx_N", "Fy_N", "Mz_Nm"):
            i = abs(group["AC_" + key] - group["R20_" + key]).idxmax()
            sample = group.loc[i].to_dict()
            sample.update(metric=key, time_s=0.003 * sample["tick"])
            worst.append(sample)
    allrows = []
    for subset, frame in [
        ("all", df),
        ("nonstress", df.loc[~df.name.isin(STRESS + EXTRAS)]),
    ]:
        for g, view in frame.groupby("group"):
            allrows.append(aggregate(subset, g, view))
    dump(out / "contact.json", allrows)
    pd.DataFrame(sections).to_csv(
        out / "contact.csv", index=False, float_format="%.10g"
    )
    pd.DataFrame(worst).to_csv(
        out / "contact_worst.csv", index=False, float_format="%.10g"
    )
    print(
        pd.DataFrame(allrows)[
            [
                "name",
                "group",
                "n",
                "Fx_N_RMS",
                "Fy_N_RMS",
                "Mz_Nm_RMS",
                "Fx_N_worst",
                "Fy_N_worst",
                "Mz_Nm_worst",
            ]
        ]
        .round(6)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
