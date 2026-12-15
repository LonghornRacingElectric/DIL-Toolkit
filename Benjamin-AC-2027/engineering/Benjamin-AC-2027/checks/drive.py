from run import *
from common import V, P, R, K, H

G = 9.80665
axles = ["FL", "FR", "RL", "RR"]


def dot(x, y):
    return (x * y).sum(axis=1)


def frames(x):
    pitch = -np.arcsin(x[:, 32])
    yaw = dot(x[:, 22:25], np.stack([x[:, 35], x[:, 29], x[:, 32]], 1))
    d = dict(
        speed_mps=x[:, 8] / 3.6,
        hand_deg=-x[:, 6] * 120,
        yaw_rps=yaw,
        lat_g=x[:, 8] / 3.6 * yaw / G,
        beta_deg=np.rad2deg(np.arctan2(x[:, 19], x[:, 21])),
        roll_deg=np.rad2deg(np.arctan2(x[:, 35], x[:, 29])),
        pitch_deg=np.rad2deg(pitch),
        torque_Nm=x[:, 26] * 3.31,
        ffb=x[:, 11],
        rpm=x[:, 9],
        gas=x[:, 4],
        brake=x[:, 5],
    )
    for i, a in enumerate(axles):
        w = x[:, 40 + i * 30 : 70 + i * 30]
        head = w[:, 15:18]
        d[a + "_Fz_N"] = w[:, 3]
        d[a + "_Fx_N"] = -w[:, 4]
        d[a + "_Fy_N"] = w[:, 5]
        d[a + "_Mz_Nm"] = w[:, 29]
        d[a + "_Mz_native"] = w[:, 6]
        d[a + "_jounce_mm"] = 1000 * (
            dot(w[:, 12:15] - x[:, 16:19], x[:, 28:31]) - (R - V["Fz"][i] / K - H)
        )
        d[a + "_travel_mm"] = 1000 * w[:, 7]
        d[a + "_camber_deg"] = np.rad2deg(-np.arcsin(w[:, 19]))
        d[a + "_alpha_deg"] = np.rad2deg(w[:, 27])
        d[a + "_kappa"] = w[:, 28]
        d[a + "_omega"] = w[:, 0]
        d[a + "_heading_deg"] = np.rad2deg(np.arctan2(dot(head, x[:, 34:37]), dot(head, x[:, 31:34])))
    return d


def report(x, start, period, tail=0.68):
    u = frames(x)
    for j in [0, 1, 2, 3]:
        t = start + j * period
        if t > x[-1, 1] + 0.01:
            break
        seg = (x[:, 1] > t - tail) & (x[:, 1] <= t)
        m = {k: float(np.mean(v[seg], dtype=np.float64)) for k, v in u.items()}
        m.update(
            {
                k + "_sd": float(np.std(u[k][seg]))
                for k in ["lat_g", "roll_deg", "speed_mps", "ffb", "yaw_rps", "torque_Nm"]
            }
        )
        m["count"] = int(seg.sum())
        yield m


def reset(l):
    l.p[10] = 0
    l.p[20] = 0
    l.p[34] = 0
    l.p[35] = 0
    l.p[36] = 0
    time.sleep(0.08)
    l.a[10] = 2
    t = time.monotonic()
    time.sleep(0.5)
    while l.a[10] == 2 or l.p[3] or l.p[4] or max(abs(l.latest()[[16, 18]])) > 0.2 or l.p[5] > 0.05:
        if time.monotonic() - t > 9:
            raise TimeoutError("session reset", l.p[:10], l.latest()[[16, 18]])
        time.sleep(0.05)
    time.sleep(0.48)
    tick = time.monotonic()
    while max(abs(l.latest()[[40, 70, 100, 130]])) > 0.1 or l.latest()[8] > 0.05:
        if time.monotonic() - tick > 3:
            raise TimeoutError("wheels still spinning after reset")
        time.sleep(0.05)


def stop(l, seconds=15):
    p = l.p
    p[11:17] = [0, 0.8 if l.latest()[39] > 0.5 else 0.32, 0, 1, 2, 0]
    p[10] = 1
    t = time.time()
    while p[5] > 0.2:
        if time.time() - t > seconds:
            raise TimeoutError("stopping", p[5])
        time.sleep(0.06)
    time.sleep(0.53)


def drive(name, speed, st1, st2, st3, delay=3.6, period=3.1, ramp=0.52):
    lab = ready()
    if lab.p[5] > 0.1:
        stop(lab)
    if abs(lab.latest()[16]) > 380 or abs(lab.latest()[18]) > 580:
        reset(lab)
    lab.p[34] = 1
    lab.p[35] = 0
    duration = delay + 3 * period
    cmd = series((duration, 0, 0, 0))
    x = run(name, cmd, lab, mode=3, params=[speed, st1, st2, st3, delay, period, ramp])
    rows = list(report(x, delay, period))
    for r in rows:
        print(
            " ".join(
                f"{r[k]:.4f}"
                for k in [
                    "speed_mps",
                    "hand_deg",
                    "lat_g",
                    "lat_g_sd",
                    "roll_deg",
                    "beta_deg",
                    "FL_heading_deg",
                    "FR_heading_deg",
                    "FL_Fz_N",
                    "FR_Fz_N",
                    "RL_Fz_N",
                    "RR_Fz_N",
                    "torque_Nm",
                ]
            ),
            flush=True,
        )
    dump(ROOT / "results" / (name + ".json"), rows)
    return rows


if __name__ == "__main__":
    drive(sys.argv[1], *map(float, sys.argv[2:]))
