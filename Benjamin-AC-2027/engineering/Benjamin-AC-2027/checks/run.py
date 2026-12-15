"""Collect AC physics frames from an isolated validation session only."""

from session import *


def ready(t=22):
    assert read()["pid"] in sessions() and not read()["driver"]
    lab = Lab()
    start = time.monotonic()
    while lab.p[0] != 2741 or lab.p[3] or lab.p[4] or lab.p[1] < 100:
        if time.monotonic() - start > t:
            lab.status()
            raise TimeoutError
        time.sleep(0.06)
    return lab


def wait_for(p, idx, limit, wtime):
    start = time.monotonic()
    while p[idx] < limit:
        if time.monotonic() - start > wtime:
            raise TimeoutError(p[:20])
        time.sleep(0.02)


def run(name, cmd, lab=None, mode=2, params=None, brake=0.27):
    lab = ready() if lab is None else lab
    p = lab.p
    assert p[0] == 2741 and not p[3] and not p[4] and p[20] == 0
    seq = np.random.randint(2, 16000000)
    assert cmd.shape[1] == 5
    n = len(cmd)
    assert n <= 4450
    p[10] = 0
    if mode in (2, 4):
        p[786432 : 786432 + n * 5] = cmd.astype("f").ravel()
    if params is not None:
        p[26 : 26 + len(params)] = params
    p[11:20] = [*cmd[0], n * 0.003, 0, n, seq]
    p[10] = mode
    time.sleep(0.12)
    t = time.monotonic()
    while p[9] < n * 0.003 + 0.05 or lab.latest()[15] != seq:
        if time.monotonic() - t > 2 * n * 0.003 + 4:
            lab.status()
            raise TimeoutError(p[:20])
        time.sleep(0.03)
    p[11:17] = [0, brake, 0, 1, 2, 0]
    p[10] = 1
    x = p[256 : 256 + 4608 * 160].reshape(-1, 160).copy()
    x = x[(x[:, 15] == seq) & (x[:, 0] < p[1])]
    x = x[x[:, 0].argsort()][:n]
    assert len(x) == n and np.all(np.diff(x[:, 0]) == 1) and x[0, 1] < 0.004, (
        len(x),
        n,
        x[0, 1],
        np.where(np.diff(x[:, 0]) != 1),
    )
    if name:
        np.save(ROOT / "results" / (name + ".npy"), x)
    return x


def series(*sections):
    return np.concatenate(
        [np.full((round(t / 0.003), 5), [th, br, st, 1, 2], dtype="f") for t, th, br, st in sections]
    )


def line(name="line", gas=0.46, dur=4.4):
    x = run(name, series((0.36, 0, 0.15, 0), (dur, gas, 0, 0), (0.48, 0, 0, 0)))
    for r in x[[135, 200, 275, 400, 550, 660, 800, 900, len(x) - 190, len(x) - 30]]:
        print(" ".join(f"{n:.3f}" for n in r[[1, 8, 9, 10, 13, 14, 40, 44, 68, 100, 104, 128]]))
    return x


if __name__ == "__main__":
    line(*[float(k) if i else k for i, k in enumerate(sys.argv[1:])])
