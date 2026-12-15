"""Generate phase-locked EV motor loops and a representative straight-line monitor."""

from common import *
import wave
from scipy.signal import resample_poly

FS = 48000


def pcm(path, y):
    buf = np.ascontiguousarray(np.round(32767 * np.clip(y, -0.996, 0.996)).astype("<i2"))
    with wave.open(str(path), "wb") as f:
        f.setframerate(FS)
        f.setsampwidth(2)
        f.setnchannels(1 if buf.ndim == 1 else buf.shape[1])
        f.writeframes(buf.tobytes())


def main():
    # One 2 s loop at 3000 rpm = 100 turns. Integer orders close exactly.
    path = CAR / "extension"
    path.mkdir(parents=True, exist_ok=True)
    t = np.arange(FS * 2) / FS

    def sine(f, phase=0):
        return np.sin(math.tau * f * t + phase)

    rng = np.random.default_rng(27075)

    def wind(lo, hi):
        f = np.fft.rfftfreq(t.size, 1 / FS)
        levels = (1 - np.exp(-((f / lo) ** 4))) * np.exp(-((f / hi) ** 2))
        z = np.fft.irfft(levels * np.exp(1j * rng.uniform(0, 2 * np.pi, len(f))))
        return z / np.max(abs(z))

    def orders(weights, phase):
        y = 0
        for k, w in weights:
            y += w * sine(k * 50, phase + 0.18 * sine(50) + 0.042 * sine(5.5))
            phase += 1.319
        return y

    rotor = orders(
        [(1, 0.12), (2, 0.22), (4, 0.47), (8, 0.75), (12, 0.26), (16, 0.17), (24, 0.10), (32, 0.035)], 0.27
    )
    motor = orders(
        [
            (3, 0.08),
            (6, 0.19),
            (10, 0.09),
            (12, 0.52),
            (18, 0.12),
            (24, 0.29),
            (36, 0.155),
            (48, 0.066),
            (60, 0.025),
        ],
        1.3,
    )
    drive = orders([(1, 0.12), (6, 0.07), (13, 0.08), (16, 0.32), (17, 0.20), (18, 0.11), (34, 0.07)], 2.01)
    tracks = {
        "rotor": rotor * (1 + 0.032 * sine(5.5)) + 0.35 * wind(72, 500),
        "stator": motor * (1 + 0.03 * sine(7.5)) + 0.28 * wind(360, 2050),
        "reduction": drive + 0.65 * wind(95, 1600),
        "fan": 0.14 * sine(183, 0.23 * sine(2)) + 0.18 * sine(366) + 0.09 * sine(540) + wind(80, 1000),
    }
    for n, data in tracks.items():
        data *= 0.83 / max(abs(data))
        pcm(path / (n + ".wav"), data)
    dump(
        RESULT / "audio_sources.json",
        {
            k: dict(
                hz=FS,
                channels=1,
                samples=len(x),
                peak=float(max(abs(x))),
                rms=float(np.sqrt(np.mean(x * x))),
                seam=float(x[0] - x[-1]),
            )
            for k, x in tracks.items()
        },
    )


if __name__ == "__main__":
    main()
