"""Condense short development comparisons to an audit table.
The completed per-run table is retained in results/scores. Development recordings
are in a separate lab archive, outside the clean rebuild and driver ZIP.
"""

from score import *


def main():
    variants = {
        "release": "Diagonal inertia only, 12.5 ms lead, tangential projection",
        "tensor": "Add the three inertia products, 12.5 ms lead",
        "yaw1": "Full point-hub yaw subtraction, 9 ms lead",
        "partial": "60 percent point-hub yaw subtraction, 9.5 ms lead, no hub-normal correction",
        "projected": "Normal projection of both force components at the hubs",
        "longitudinal": "Normal projection of longitudinal force only",
        "balance": "Longitudinal plus 18.75 Nm forward static pitch couple",
        "combined": "Pitch couple, longitudinal at hubs, lateral at CG",
    }
    path = RESULT / "scores"
    path.mkdir(exist_ok=True)
    rows = []
    for label, trial in variants.items():
        root = folder(label)
        if not root.exists():
            raise FileNotFoundError(
                "Use the recorded calibration_trials.csv or restore the development archive before rerunning."
            )
        for name in DYNAMIC:
            if not (root / (name + ".npz")).exists():
                continue
            x = ac(label, name)
            r = bob(name, "original")  # Historical comparisons used the first solver grid.
            if abs(x.speed_mps.iloc[0] - r.speed_mps.iloc[0]) > 0.05:
                rows.append(
                    dict(
                        variant=label,
                        description=trial,
                        name=name,
                        status="Invalid entry speed after a spin. Excluded and followed by per-test resets.",
                    )
                )
                continue
            q = compare(x, r, name)
            subset = {
                k: v
                for k, v in q.items()
                if k.endswith("_rms")
                or "t75" in k
                or "y75" in k
                or k in ["yaw_lag_ms", "AC_yaw_peak_rps", "AC_rear_slip_peak"]
            }
            rows.append(
                dict(
                    variant=label,
                    description=trial,
                    name=name,
                    status="development",
                    **subset,
                )
            )
    out = pd.DataFrame(rows)
    out.to_csv(path / "calibration_trials.csv", index=False, float_format="%.9g")
    print("Trial results", len(rows), "invalid", sum(out.status != "development"))
    t = out.query('name in ["slalom","hairpin"]')
    print(
        t[
            [
                "variant",
                "name",
                "yaw_rps_rms",
                "roll_deg_rms",
                "beta_deg_rms",
                "Fz_N_rms",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
