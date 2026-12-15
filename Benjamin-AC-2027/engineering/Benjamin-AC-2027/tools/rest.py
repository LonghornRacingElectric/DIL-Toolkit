"""Create all the 0.5 ms launches in a single pinned reference run.
The 1 ms files remain untouched for numerical comparisons. No AC reads.
"""

from concurrent.futures import ProcessPoolExecutor
from maneuvers import SRC, trial, np, pd
from lane import trial_lane
from scenes import EDGES, SCENES


def generate(name):
    guided = name.startswith("lane_")
    scene = name.removeprefix("lane_")
    assert SCENES[scene][0] == 0
    if guided:
        trial_lane(scene, guided=True, fine=True)
    else:
        trial(scene, relaxed=True, check=True)
    base = SRC / "maneuvers"
    path = base / (name + "_transient_fine.csv")
    old = pd.read_csv(base / (name + "_transient.csv"))
    new = pd.read_csv(path)
    assert set(old.columns) == set(new.columns) and np.array_equal(
        old.time_s, new.time_s
    )
    assert np.allclose(old.gas, new.gas) and np.allclose(old.brake, new.brake)
    if not guided:
        assert np.allclose(old.hand_deg, new.hand_deg)
    check = SRC / "refinement" / (name + "_41_500us.csv")
    if check.exists():
        df = pd.read_csv(check)
        assert np.allclose(
            new[df.columns].to_numpy(), df.to_numpy(), rtol=2e-8, atol=1e-7
        )
    return path.name


if __name__ == "__main__":
    names = [
        "accel",
        "lane_accel",
        "fast",
        "lane_fast",
        "pull",
        "launch",
        "wide",
        *EDGES,
    ]
    with ProcessPoolExecutor(max_workers=8) as pool:
        files = list(pool.map(generate, names))
    print(len(files), "verified reference trajectories")
