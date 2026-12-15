"""Flat-road equilibrium targets for a series of signed handwheel commands."""

from reference import *


def main():
    cases = [
        (16, 0),
        (16, 6),
        (16, 12),
        (16, 16),
        (16, 18),
        (16, -6),
        (16, -12),
        (16, -16),
        (16, -18),
        (12, 12),
        (12, 22),
        (12, 29),
        (12, -12),
        (12, -22),
        (12, -29),
        (9.5, 22),
        (9.5, 39),
        (9.5, 45),
        (9.5, -22),
        (9.5, -39),
        (9.5, -45),
    ]
    model = create()
    print("max linkage solve residual", model.parameters.kinematics.max_constraint_residual_m, flush=True)
    rows = []
    for v, h in cases:
        row, x, y = solve_steady(model, v, h)
        rows.append(row)
        print(
            "%6g %+4d  %.4fg  roll %+.3f  beta %+.2f  axle %.2f  residual %.3g"
            % (v, h, *[row[n] for n in ["lat_g", "roll_deg", "beta_deg", "torque_Nm", "residual"]]),
            flush=True,
        )
    pd.DataFrame(rows).to_csv(SRC / "turns.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main()
