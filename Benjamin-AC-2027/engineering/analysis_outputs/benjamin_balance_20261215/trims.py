"""Independent constant-speed signed steering sweeps. All outputs are BobSim only."""

import concurrent.futures as cf
import pandas as pd
from pathlib import Path
from reference import create, solve_steady

DEST = Path("/balance/bob")


def run(job):
    v, sgn = job
    m = create(41)
    seed = None
    rows = []
    for h in range(0, {10: 91, 16: 64, 22: 54}[v]):
        row, x, _ = solve_steady(m, v, h * sgn, seed=seed)
        row.update(side=sgn)
        rows.append(row)
        if row["residual"] < 1e-6:
            seed = x
        if h > 0 and row["residual"] >= 1e-6:
            print("residual", v, sgn, h, row["residual"])
            break
    t = pd.DataFrame(rows)
    q = t[t.residual < 1e-6]
    r = q.loc[abs(q.lat_g).idxmax()]
    print(
        v,
        sgn,
        len(q),
        "peak g",
        round(r.lat_g, 4),
        "hand",
        r.hand_deg,
        "terminal g",
        round(q.lat_g.iloc[-1], 4),
    )
    return t


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    with cf.ProcessPoolExecutor(6) as pool:
        out = list(pool.map(run, [(v, s) for v in [10, 16, 22] for s in [1, -1]]))
    pd.concat(out, ignore_index=True).to_csv(DEST / "trims.csv", index=False, float_format="%.12g")
