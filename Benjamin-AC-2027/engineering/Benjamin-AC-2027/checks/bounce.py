"""Flat pad virtual body rig, paired with tools/compliance.py."""

from drive import *
import pandas as pd


def score(dst):
    ref = pd.read_csv(ROOT / "inputs/compliance.csv")
    x = np.load(dst / "compliance.npz")["x"].astype(float)
    assert (
        abs(x[:, [13, 14, 27]] - ref[["force_N", "roll_command_Nm", "pitch_command_Nm"]].to_numpy()).max()
        < 0.001
    )
    a = frames(x)
    cg = (
        x[:, 16:19]
        + (V["cg"][0] - V["sprung_cg"][0]) * x[:, 31:34]
        + (V["cg"][2] - V["sprung_cg"][2]) * x[:, 28:31]
    )
    a["heave_mm"] = 1000 * (cg[:, 1] - cg[:60, 1].mean())
    t = np.arange(len(x)) * 0.003
    a["time_s"] = t
    watch = ["heave_mm", "roll_deg", "pitch_deg"] + [
        ax + "_" + out for ax in axles for out in ("Fz_N", "jounce_mm")
    ]
    m = pd.DataFrame({key: a[key] for key in ["time_s"] + watch})
    m.to_csv(dst / "compliance.csv", index=False, float_format="%.11g")
    detail = []
    for k in watch:
        qr = m[k]
        rb = ref[k]
        err = qr - rb
        response = err - err.iloc[0]
        detail.append(
            dict(
                variable=k,
                response_RMS=np.sqrt((response**2).mean()),
                response_worst=abs(response).max(),
                AC_peak_delta=(qr - qr[0]).abs().max(),
                BobSim_peak_delta=(rb - rb[0]).abs().max(),
                AC_initial=qr[0],
                BobSim_initial=rb[0],
                MAE=abs(err).mean(),
                RMS=np.sqrt((err**2).mean()),
                worst=abs(err).max(),
            )
        )
    df = pd.DataFrame(detail)
    print(df.round(5).to_string(index=False))
    df.to_csv(dst / "compliance_scores.csv", index=False, float_format="%.10g")


def main(tag):
    dst = ROOT / "results/runs" / tag
    dst.mkdir(parents=True, exist_ok=True)
    if not (dst / "compliance.npz").exists():
        lab = ready()
        reset(lab)
        cmd = series((5.1, 0.0, 0.0, 0.0))
        cmd[:, 4] = 1
        x = run(None, cmd, lab, mode=5, params=[0, 0, 0, 0, 0, 0, 0, 0, 1])
        assert len(x) == 1700 and x[:, 8].max() < 0.5
        np.savez_compressed(dst / "compliance.npz", x=x)
        reset(lab)
    score(dst)


if __name__ == "__main__":
    main(sys.argv[1])
