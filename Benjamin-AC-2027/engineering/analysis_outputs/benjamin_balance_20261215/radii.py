"""Solve the rising branch of fixed-radius tests in the same independent BobSim model."""

import concurrent.futures as cf
import pandas as pd
import numpy as np
from pathlib import Path
from reference import create, solve_steady, G


def sweep(key):
    radius, s = key
    m = create(41)
    rows = []
    seed = None
    h = s * np.degrees(m.parameters.wheelbase_m / radius) * 4.22694
    v0 = None
    for g in [
        0.40,
        0.60,
        0.80,
        0.90,
        1.0,
        1.10,
        1.15,
        1.17,
        1.18,
        1.19,
        1.20,
        1.21,
        1.22,
        1.23,
        1.24,
        1.25,
        1.26,
        1.27,
        1.28,
        1.29,
        1.30,
    ]:
        v = np.sqrt(radius * g * G)
        if seed is not None:
            seed[10:14] *= v / v0
        row, x, _ = solve_steady(m, v, h, r=s * v / radius, seed=seed)
        if row["residual"] >= 1e-6:
            break
        assert abs(row["radius_m"] - radius) < 1e-6
        row.update(side=s, target_g=g)
        rows.append(row)
        seed = x.copy()
        v0 = v
    print(key, "last conclusive", [(r["target_g"], round(r["hand_deg"], 3)) for r in rows], flush=True)
    assert rows[-1]["target_g"] >= 1.17
    return pd.DataFrame(rows)


if __name__ == "__main__":
    with cf.ProcessPoolExecutor(4) as pool:
        output = list(pool.map(sweep, [(r, s) for r in (9.125, 20.0) for s in [1, -1]]))
    pd.concat(output, ignore_index=True).to_csv(
        Path("/balance/bob/radii.csv"), index=False, float_format="%.12g"
    )
