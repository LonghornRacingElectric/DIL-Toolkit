"""Build the Windows team distribution from immutable Git blobs. Python 3.10+."""

import argparse
import configparser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DATA = "LHRe DIL v0.32 (2026)/data/"
ASSETS = "car-assets/"
CAR_ID = "lhre_dil"
PREFIX = f"content/cars/{CAR_ID}/"
INPUTS = ["VERSION", ASSETS, DATA, "release/", "tools/release.py", "tests/"]
SEMVER = r"(?:0|[1-9][0-9]*)"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def load_tree(commit):
    listing = git("ls-tree", "-rz", commit, "--", *INPUTS)
    blobs = {}
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as reader:
        try:
            for row in listing.split(b"\0"):
                if not row:
                    continue
                meta, raw_name = row.split(b"\t", 1)
                mode, kind, oid = meta.split()
                if mode not in (b"100644", b"100755") or kind != b"blob":
                    raise ValueError(f"Unexpected Git object: {row!r}")
                reader.stdin.write(oid + b"\n")
                reader.stdin.flush()
                actual, kind, size = reader.stdout.readline().split()
                if actual != oid or kind != b"blob":
                    raise ValueError("Git returned the wrong object")
                payload = reader.stdout.read(int(size))
                if len(payload) != int(size) or reader.stdout.read(1) != b"\n":
                    raise ValueError("Incomplete Git object")
                blobs[raw_name.decode("utf-8")] = payload
        finally:
            reader.stdin.close()
    if reader.returncode:
        raise RuntimeError("git cat-file failed")
    return blobs


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("ascii")


def ini(raw):
    parser = configparser.ConfigParser(interpolation=None, strict=False, inline_comment_prefixes=(";",))
    # Some AC files place the semicolon directly after the value.
    parser.read_string("\n".join(line.partition(";")[0] for line in raw.decode("utf-8-sig").splitlines()))
    return parser


def validate_car(car):
    for key in car:
        if (not re.fullmatch(r"[A-Za-z0-9_. /-]+", key) or
                any(part in (".", "..", "") for part in key.split("/"))):
            raise ValueError(f"Invalid package path: {key}")
    if len({p.casefold() for p in car}) != len(car):
        raise ValueError("Filename collision on Windows")
    required = {"collider.kn5", "driver_base_pos.knh", "ui/badge.png", "ui/ui_car.json",
                "data/car.ini", "data/engine.ini", "data/lods.ini", "data/tyres.ini",
                "data/ai_tyres.ini", f"sfx/{CAR_ID}.bank", "sfx/GUIDs.txt"}
    if "data.acd" in car or not any(p.startswith("skins/") and p.endswith("/ui_skin.json") for p in car):
        raise ValueError("Expected loose physics and a selectable livery")
    for name, raw in car.items():
        if not (name.startswith("data/") and name.endswith(".ini")):
            continue
        for line in raw.decode("utf-8-sig").splitlines():
            value = line.partition(";")[0].partition("=")[2].strip()
            suffix = PurePosixPath(value).suffix.lower()
            folder = {".lut": "data/", ".rto": "data/", ".kn5": "", ".ksanim": "animations/"}.get(suffix)
            if folder is not None:
                required.add(folder + value)
    missing = required - car.keys()
    if missing:
        raise ValueError(f"Missing referenced car files: {sorted(missing)}")
    for event in (f"event:/cars/{CAR_ID}/engine_int", f"bank:/{CAR_ID}"):
        if event.encode() not in car["sfx/GUIDs.txt"]:
            raise ValueError(f"Missing FMOD mapping: {event}")
    tires = ini(car["data/tyres.ini"])
    if tires["COMPOUND_DEFAULT"].getint("INDEX") != 0 or "R20" not in ini(car["data/ai_tyres.ini"]):
        raise ValueError("Expected player and AI default R20 compound")
    for axle in ("FRONT", "REAR"):
        tire = tires[axle]
        if (tire["NAME"], tire["SHORT_NAME"], tire.getfloat("PRESSURE_STATIC")) != ("Hoosier R20 Round 9", "R20", 12):
            raise ValueError(f"Unexpected default {axle} tire")
        for axis, nominal in (("X", 1.32004482), ("Y", 1.52042885)):
            filename = f"d{axis.lower()}_R20.lut"
            if tire[f"D{axis}_CURVE"] != filename or abs(tire.getfloat(f"D{axis}_REF") - nominal) > 1e-6:
                raise ValueError(f"Unexpected {axle} {axis} calibration")
            points = [tuple(map(float, line.split(b"|"))) for line in car[f"data/{filename}"].splitlines() if line.strip()]
            bracket = next((a, b) for a, b in zip(points, points[1:]) if a[0] <= 667 <= b[0])
            (x0, y0), (x1, y1) = bracket
            if abs(y0 + (667 - x0) * (y1 - y0) / (x1 - x0) - nominal) > 1e-6:
                raise ValueError(f"Incorrect scaled grip in {filename}")
    if ini(car["data/engine.ini"])["ENGINE_DATA"].getint("LIMITER") != 5600:
        raise ValueError("Expected the production engine limiter")


def make_release(files, version, commit, output):
    car = {p[len(ASSETS):]: data for p, data in files.items() if p.startswith(ASSETS)}
    if any(p.startswith("data/") for p in car):
        raise ValueError("Physics belongs in the single tracked data tree")
    car.update({"data/" + p[len(DATA):]: data for p, data in files.items() if p.startswith(DATA)})
    # AC rewrites this file on load with CRLF. Ship the same bytes it writes.
    nodes = "data/proview_nodes.ini"
    car[nodes] = car[nodes].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    ui = json.loads(car["ui/ui_car.json"])
    ui["version"] = version
    car["ui/ui_car.json"] = json_bytes(ui)
    validate_car(car)
    tag = "v" + version
    archive = output / f"LHRe-DIL-{tag}.zip"
    template = files["release/Install-with-Codex.md"].decode().replace("@TAG@", tag)
    manifest = {"schema": 1, "version": version, "car_id": CAR_ID, "commit": commit,
                "files": {p: sha256(data).hexdigest() for p, data in car.items()}}
    members = {PREFIX + p: data for p, data in car.items()}
    members.update({"manifest.json": json_bytes(manifest), "install.ps1": files["release/install.ps1"],
                    "Install-with-Codex.md": template.replace("@VERIFY@", "The separately downloadable guide includes the ZIP checksum.").encode()})
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as bundle:
        for name, data in sorted(members.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, data)
    digest = file_hash(archive)
    verify = (f"Before extraction, run `Get-FileHash -Algorithm SHA256 -LiteralPath` with the ZIP path. "
              f"Require this SHA-256: `{digest}`. Stop on a mismatch.")
    (output / f"Install-LHRe-DIL-{tag}.md").write_bytes(template.replace("@VERIFY@", verify).encode())
    return archive.name, digest


def file_hash(path):
    h = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tag", action="store_true", help="Create the local annotated release tag after validation")
    mode.add_argument("--candidate", action="store_true", help="Build committed inputs before tagging")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    dirty = git("status", "--porcelain", "--untracked-files=all", "--", *INPUTS)
    if dirty:
        raise SystemExit("Commit the release inputs first:\n" + dirty.decode())
    commit = git("rev-parse", "HEAD").decode().strip()
    files = load_tree(commit)
    version = files["VERSION"].decode().strip()
    if not re.fullmatch(rf"{SEMVER}\.{SEMVER}\.{SEMVER}", version):
        raise SystemExit("Stable releases require MAJOR.MINOR.PATCH without leading zeroes")
    tag = f"v{version}"
    tag_ref = f"refs/tags/{tag}"
    exists = bool(git("tag", "--list", tag).strip())
    if exists:
        if (git("cat-file", "-t", tag_ref).strip() != b"tag" or
                git("rev-parse", tag_ref + "^{commit}").decode().strip() != commit):
            raise SystemExit(f"{tag} already exists with a different commit or tag type. Bump VERSION.")
    elif not (args.tag or args.candidate):
        raise SystemExit(f"Missing {tag}. Use --candidate to test, then --tag to release.")
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out) as temp:
        staged = Path(temp)
        name, digest = make_release(files, version, commit, staged)
        if exists:
            annotation = git("for-each-ref", "--format=%(contents)", tag_ref).decode()
            if f"{name} SHA-256 {digest}" not in annotation.splitlines():
                raise SystemExit(f"Rebuilt ZIP does not match the checksum recorded in {tag}.")
        for item in staged.iterdir():
            dest = args.out / item.name
            if dest.exists() and file_hash(dest) != file_hash(item):
                raise SystemExit(f"Different output exists at {dest}. Use a separate --out directory.")
        if args.tag and not exists:
            git("tag", "-a", tag, commit, "-m", f"LHRe DIL {tag}\n\n{name} SHA-256 {digest}")
        for item in staged.iterdir():
            item.replace(args.out / item.name)
    print(f"{tag} commit {commit}\n{args.out / name}\nSHA-256 {digest}")


if __name__ == "__main__":
    main()
