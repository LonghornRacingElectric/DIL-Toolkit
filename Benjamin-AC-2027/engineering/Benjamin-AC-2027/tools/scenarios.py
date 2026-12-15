"""Prescribed-radius equilibria for track checks and a sensitivity to model extensions."""

from reference import *


def sweep():
    model = create()
    rows = []
    for radius in [9.125, 25]:
        for sign in [1, -1]:
            print("radius", radius, "side", sign, flush=True)
            last = None
            for g in [
                0.5,
                0.75,
                0.9,
                1.0,
                1.1,
                1.15,
                1.20,
                1.225,
                1.25,
                1.27,
                1.29,
                1.31,
                1.33,
                1.35,
                1.37,
                1.39,
                1.41,
                1.43,
                1.45,
            ]:
                v = np.sqrt(g * G * radius)
                yaw = sign * v / radius
                steer = sign * 4.22694 * np.degrees(np.arctan2(model.parameters.wheelbase_m, radius))
                if last is not None:
                    x = last.copy()
                    x[10:14] *= v / v0
                else:
                    x = None
                row, x, state = solve_steady(model, v, steer, yaw, x)
                row["min_load_N"] = min(row[k + "_Fz_N"] for k in axles)
                row["max_angle_deg"] = max(abs(row[k + "_alpha_deg"]) for k in axles)
                rows.append(row)
                if row["residual"] > 1e-6 or row["min_load_N"] < 5:
                    print(
                        "first nonqualification",
                        g,
                        "last solved",
                        None if last is None else round(v0, 4),
                        flush=True,
                    )
                    break
                last = x
                v0 = v
            else:
                print("all solved")
    pd.DataFrame(rows).to_csv(SRC / "circles.csv", index=False, float_format="%.12g")
    controls = pd.read_csv(SRC / "turns.csv")
    controls = controls[controls.hand_deg != 0]
    rows = []
    for s in controls.itertuples():
        row, _, _ = solve_steady(model, s.speed_mps, s.hand_deg, bare=True)
        rows.append(row)
    pd.DataFrame(rows).to_csv(SRC / "turns_bare.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    sweep()
