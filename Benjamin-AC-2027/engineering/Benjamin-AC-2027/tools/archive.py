"""Write a local, reproducible engineering archive with no user settings or game binaries."""

from pathlib import Path
from hashlib import sha256
import tempfile
import json
import zipfile
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
NAME = "Benjamin-2027-Engineering.zip"
TARGET = OUT / NAME
INDEX = OUT / "Engineering-SHA256.txt"
PREFIX = "Benjamin-AC-2027/"


def inventory():
    v = json.loads((ROOT / "results/verification.json").read_text())
    files = {}

    def add(path, expected=None):
        f = ROOT / path
        assert (
            f.is_file() and f.resolve() == f.absolute() and ROOT in f.resolve().parents
        )
        assert not f.is_symlink()
        key = Path(path).as_posix()
        digest = sha256(f.read_bytes()).hexdigest()
        if expected is not None and digest != expected:
            raise ValueError("Unexpected change to " + key)
        files[key] = digest

    for p in [
        "README.md",
        "requirements.txt",
        "BobSim.ps1",
        "build.py",
        "install.py",
        "out/manifest.json",
        "out/SHA256SUMS.txt",
        "assets/preview.jpg",
        "docs/Calibration.md",
        "docs/Reproduction.md",
        "docs/Cockpit.png",
        "docs/Rear.jpg",
        "docs/Rear-spin.png",
        "docs/Front-lock.png",
        "docs/Benjamin-EV.wav",
        "results/audio_sources.json",
        "results/circuit_check.json",
        "results/driver_check.json",
        "results/kernel_check.json",
        "results/verification.json",
    ]:
        add(p)
    add("docs/Validation.html", v["report_sha256"])
    add("out/Benjamin-2027-R20-AC.zip", v["zip_sha256"])
    for folder, patterns in {
        "checks": ["*.py", "*.lua"],
        "tools": ["*.py"],
        "src": ["*.lua", "*.json", "*.in"],
    }.items():
        for pat in patterns:
            for f in (ROOT / folder).glob(pat):
                add(f.relative_to(ROOT))
    for name, k in [
        ("inputs", "input_hashes"),
        ("results/runs", "evidence_files"),
        ("results/scores", "score_hashes"),
    ]:
        for f, digest in v[k].items():
            assert Path(f).suffix in (".npz", ".json", ".csv")
            add(name + "/" + f, digest)
    for f, digest in json.loads((OUT / "manifest.json").read_text()).items():
        add("out/assettocorsa/" + f, digest)
    for k in [k for k in files if k.endswith(".md")]:
        for ref in re.findall(r"\]\(([^)]+)\)", (ROOT / k).read_text(encoding="utf8")):
            if ref.startswith("https://"):
                continue
            key = ((ROOT / k).parent / ref).resolve().relative_to(ROOT).as_posix()
            assert key in files or any(name.startswith(key + "/") for name in files), (
                k,
                ref,
            )
    return dict(sorted(files.items()))


def verify(package, files):
    with zipfile.ZipFile(package) as z:
        assert z.namelist() == [PREFIX + k for k in files] + [
            PREFIX + "Engineering-files.sha256"
        ]
        digest = "".join(f"{d}  {k}\n" for k, d in files.items())
        assert z.read(PREFIX + "Engineering-files.sha256").decode() == digest
        for k, d in files.items():
            assert sha256(z.read(PREFIX + k)).hexdigest() == d
    with package.open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest() + "  " + NAME + "\n"


def main(check):
    if not __debug__:
        raise RuntimeError("Enable assertions for archive verification")
    files = inventory()
    if not check:
        with tempfile.TemporaryDirectory(dir=OUT, prefix="engineering-") as d:
            temp = Path(d) / NAME
            with zipfile.ZipFile(temp, "w") as z:

                def write(k, data):
                    header = zipfile.ZipInfo(PREFIX + k, (2026, 12, 15, 0, 0, 0))
                    header.external_attr = 0o100644 << 16
                    method = (
                        zipfile.ZIP_STORED
                        if k.endswith((".npz", ".zip", ".png", ".jpg"))
                        else zipfile.ZIP_DEFLATED
                    )
                    z.writestr(header, data, compress_type=method, compresslevel=6)

                for k in files:
                    write(k, (ROOT / k).read_bytes())
                write(
                    "Engineering-files.sha256",
                    "".join(f"{v}  {k}\n" for k, v in files.items()).encode(),
                )
            checksum = verify(temp, files)
            temp.replace(TARGET)
            INDEX.write_text(checksum, encoding="ascii", newline="\n")
    assert verify(TARGET, files) == INDEX.read_text(encoding="ascii")
    print(len(files), "project files verified", TARGET.stat().st_size, "bytes")
    print(INDEX.read_text(encoding="ascii").strip())


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("Usage: python tools/archive.py [--check]")
    main(bool(sys.argv[1:]))
