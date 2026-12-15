"""Separate the effect of extra peak grip from the shape of the understeer curve."""

import pandas as pd
import numpy as np
from scipy.interpolate import PchipInterpolator
from samples import RESULT, save
from steady import signed_axis


def run():
    d = signed_axis(pd.read_csv(RESULT / "steady.csv"))
    out = []
    for (v, s, model), g in d.groupby(["v", "side", "model"]):
        g = g.sort_values("u")
        g = g.iloc[: g.g.argmax() + 1].reset_index(drop=True)
        peak = g.g.iloc[-1]
        pct = g.g / peak
        k = np.where(pct.values >= 0.99)[0][0]
        assert (np.diff(pct[: k + 1]) > 0).all()
        g = g.iloc[: k + 1]
        x = pct.iloc[: k + 1].to_numpy()
        for a, b in [(0.40, 0.70), (0.7, 0.90), (0.90, 0.98), (0.90, 0.95), (0.95, 0.98), (0.98, 0.99)]:
            assert x[0] <= a and x[-1] >= b

            def slope(key, smooth=False):
                if smooth:
                    p, q = PchipInterpolator(x, g[key])([a, b])
                else:
                    p, q = np.interp([a, b], x, g[key])
                return (q - p) / (peak * (b - a))

            h0, h1 = np.interp([a, b], x, g.u)
            out.append(
                dict(
                    model=model,
                    v=v,
                    side=s,
                    from_fraction=a,
                    to_fraction=b,
                    peak_g=peak,
                    from_g=a * peak,
                    to_g=b * peak,
                    from_hand_abs_deg=h0,
                    to_hand_abs_deg=h1,
                    K_deg_per_g=slope("excess"),
                    wheel_K_deg_per_g=slope("measured"),
                    pchip_K_deg_per_g=slope("excess", True),
                )
            )
    f = save(out, "relative_gradients")
    keys = ["v", "side", "from_fraction", "to_fraction"]
    pair = f[f.model == "BobSim"].merge(
        f[f.model == "AC"], on=keys, suffixes=("_bob", "_ac"), validate="1:1"
    )
    for name in ("K_deg_per_g", "wheel_K_deg_per_g", "pchip_K_deg_per_g"):
        pair[name + "_delta_pct"] = 100 * (pair[name + "_ac"] / pair[name + "_bob"] - 1)
    save(pair, "relative_comparison")
    print(
        pair.groupby(["from_fraction", "to_fraction"])[
            ["K_deg_per_g_delta_pct", "wheel_K_deg_per_g_delta_pct", "pchip_K_deg_per_g_delta_pct"]
        ]
        .agg(lambda x: max(abs(x)))
        .round(3)
        .to_string()
    )


if __name__ == "__main__":
    run()
