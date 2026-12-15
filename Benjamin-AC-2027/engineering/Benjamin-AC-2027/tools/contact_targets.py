"""Evaluate the independent Round 9 Python model at observed, flat-pad wheel states.
No simulator code is evaluated. Input to this test comes from archived measurements.
Run in the pinned container with BobSim.ps1 -Study contact_targets.
"""

from targets import ROOT, MF, SRC, Path, sha, np, dump, os


def main():
    path = ROOT / "results/runs/final"
    files = []
    for p in sorted(path.glob("*.npz")):
        if p.stem.startswith("edge"):
            continue
        with np.load(p, allow_pickle=False) as z:
            if "pre" in z.files:
                files.append(p)
    assert len(files) == 21
    data = {}
    for p in files:
        with np.load(p, allow_pickle=False) as z:
            x = z["x"][int(z["pre"]) :].astype(float)
        assert (x[:, 14] == 0).all() and (x[:, 38] == 1).all()
        w = x[:-1, 40:].reshape(-1, 4, 30)
        load = w[:, :, 3]
        alpha = w[:, :, 27]
        kappa = w[:, :, 28]
        axis = w[:, :, 18:21]
        velocity = w[:, :, 21:24]
        gamma = np.arcsin(axis[:, :, 1])
        vx = (
            axis[:, :, 0] * velocity[:, :, 2] - axis[:, :, 2] * velocity[:, :, 0]
        ) / np.hypot(axis[:, :, 0], axis[:, :, 2])
        fx, fy, _, _, mz = MF.evaluate(load, alpha, kappa, gamma, vx)
        pred = np.stack((fx, fy, mz), axis=-1)
        assert np.isfinite(pred).all()
        data[p.stem] = pred
    n = sum(v.size // 3 for v in data.values())
    assert n == 108368
    out = SRC / "contact_targets.npz"
    np.savez_compressed(out, **data)
    dump(
        SRC / "contact_sources.json",
        dict(
            method=sha(Path(__file__)),
            evaluator=sha(Path("/evaluator/tire.py")),
            image=os.getenv("IMAGE_ID"),
            npz=sha(out),
            columns=["Fx_N", "Fy_N", "Mz_Nm"],
            wheel_pairs=n,
            inputs={p.name: sha(p) for p in files},
        ),
    )
    print("Archived", n, "independent evaluations over", len(files), "AC runs")


if __name__ == "__main__":
    main()
