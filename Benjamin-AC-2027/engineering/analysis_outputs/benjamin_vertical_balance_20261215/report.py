"""Make a self-contained, local chart of measured normal load versus cornering intensity."""

import json
from measure import ROOT, OUT, W
import pandas as pd

s = pd.read_csv(OUT / "paired_steady.csv")
cols = [
    "v",
    "h",
    "lat_g_bob",
    "lat_g_ac",
    "normal_N_bob",
    "normal_N_ac",
    "rear_N_bob",
    "rear_N_ac",
    "min_N",
    "loads_inside",
    "projected_lateral_N",
]
d = s[cols].sort_values(["v", "h"])
assert len(d) == 144 and not d.duplicated(["v", "h"]).any()
payload = d.to_json(orient="records", double_precision=8, force_ascii=False)
txt = (ROOT / "view.template").read_text(encoding="utf8")
assert txt.count("@ROWS@") == 1 and txt.count("@W@") == 1
(ROOT / "Load-balance.html").write_text(
    txt.replace("@ROWS@", payload).replace("@W@", json.dumps(W)), encoding="utf8"
)
print("Built", len(d), "paired steering stations")
