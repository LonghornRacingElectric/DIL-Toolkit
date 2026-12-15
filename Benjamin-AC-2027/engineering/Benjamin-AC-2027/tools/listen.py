"""Dry mono sound preview using the shipped waves and measured in-game RPM and pedals."""

from common import *
from audio import FS, pcm
from scipy.io.wavfile import read
from scipy.signal import lfilter
import pandas as pd


def main():
    trace = pd.read_csv(RESULT / "runs/final/long.csv")
    tt = np.arange(12.5 * FS) / FS

    # Half a second of startup fan before the release of the brake.
    def curve(n):
        return np.interp(tt - 0.5, trace.time_s, trace[n])

    def smooth(x):
        weight = math.exp(-30 / FS)
        return lfilter([1 - weight], [1, -weight], x)

    tq = np.abs(curve("torque_Nm")) / V["driveline"]["pDriveline"]["finalDriveRatio"]
    load = np.minimum(1, np.maximum(tq / 219.6, tq * curve("rpm") * math.pi / 30 / 76000))
    u = smooth(0.16 * curve("gas") + 0.84 * load)
    b = curve("brake")
    speed = smooth(curve("rpm").clip(0, 7100))
    hi = np.minimum(1.0, speed / 6200)
    moving = np.minimum(1.0, speed / 440)
    pitch = np.maximum(0.105, speed / 3000)
    amp = [
        moving * (0.16 + 0.14 * hi + 0.14 * u),
        moving * (0.021 + 0.46 * u**1.35) * (0.56 + hi * 0.44),
        moving * (0.10 + 0.15 * (1 - u) + 0.065 * b + 0.1 * hi),
        0.042 + 0.061 * hi,
    ]
    rendered = 0
    for name, rate, volume in zip(
        ["rotor", "stator", "reduction", "fan"], [pitch] * 3 + [0.92 + 0.19 * hi], amp
    ):
        fs, y = read(CAR / "extension" / (name + ".wav"))
        assert fs == FS and y.dtype == np.int16 and y.shape == (2 * FS,)
        p = np.cumsum(rate) % len(y)
        i = p.astype(int)
        q = p - i
        x = y.astype(np.float64) / 32768
        rendered += 0.66 * volume * (x[i] * (1 - q) + x[(i + 1) % len(x)] * q)
    level = np.max(abs(rendered))
    assert level < 1
    envelope = np.minimum(np.minimum(tt / 0.08, (tt[-1] - tt) / 0.33), 1)
    y = 0.86 / level * rendered * envelope
    out = ROOT / "docs" / "Benjamin-EV.wav"
    out.parent.mkdir(exist_ok=True)
    pcm(out, y)
    print(
        out.name,
        len(y) / FS,
        "s native mix peak",
        round(level, 4),
        "sample peak",
        round(np.max(abs(y)), 3),
        "rms dBFS",
        round(20 * np.log10(np.sqrt(np.mean(y * y))), 2),
    )


if __name__ == "__main__":
    main()
