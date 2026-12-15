"""Find the first departure from the positive-slip R20 range under a 300 ms ramp."""

from dynamic import *
from scenes import EDGES
from score import bob, corners, at, folder, ac, RESULT


def crossing(d):
    r = corners(d, "kappa")[:, 2:].max(axis=1)
    g = d.copy()
    g["k"] = r
    return dict(
        k_max=float(r.max()),
        outside_positive_slip=bool(r.max() > 0.25),
        t_exit_s=at(g, "k", 0.25),
        end_speed_mps=g.speed_mps.iloc[(g.time_s - 1.38).abs().idxmin()],
        end_yaw_rps=g.yaw_rps.iloc[(g.time_s - 1.38).abs().idxmin()],
    )


def main(key):
    rows = []
    lab = None
    for name in EDGES:
        if not (folder(key) / (name + ".npz")).exists():
            if lab is None:
                lab = ready()
            run_case(key, name, lab, save_raw=True)
        r = bob(name)
        a = ac(key, name)
        a = a[a.time_s <= 1.38]
        assert np.max(abs(a.gas.to_numpy()[::2] - r.gas.to_numpy())) < 1e-5
        row = {"pedal": float(name[4:]) * 0.001, "rise_s": 0.3}
        for prefix, df in [("AC", a), ("BobSim", r)]:
            row.update({prefix + "_" + k: v for k, v in crossing(df).items()})
        rows.append(row)
    if lab is not None:
        reset(lab)
    df = pd.DataFrame(rows)
    df.to_csv(folder(key) / "threshold.csv", index=False, float_format="%.9g")
    print(
        df[["pedal", "BobSim_k_max", "AC_k_max", "BobSim_t_exit_s", "AC_t_exit_s"]]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main(sys.argv[1])
