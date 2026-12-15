"""Package the existing engineering runs. No simulation, network call or game install."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parents[1]
V = (HERE / "VERSION").read_text().strip()
TAG = "benjamin-ac-v" + V
ROOT = "https://github.com/LonghornRacingElectric/DIL-Toolkit"
BASE = ROOT + "/releases/download/" + TAG + "/"
BUNDLE = "Benjamin-AC-2027-Engineering-v" + V + ".zip"
ARCHIVE = BASE + BUNDLE
MODEL = "Benjamin-AC-2027"
SHELL = MODEL + "-Orion"
STUDIES = ("benjamin_ac_feasibility_20261214", "benjamin_ac_overview_20261215",
           "benjamin_balance_20261215", "benjamin_power_cause_20261215",
           "benjamin_vertical_balance_20261215")
CODE = {".py", ".ps1", ".lua", ".in", ".cpp", ".mjs", ".js", ".css", ".template"}
TABLE = {".json", ".csv", ".sha256", ".txt", ".ini"}
URL = re.compile(r"https://[a-z0-9.-]+\.(?:slack|sharepoint)\.com/[^'\" )\n]+", re.I)


def allowed(source, name):
    """Allow only the original project, runs, reports and specifically named media."""
    p = Path(name)
    if set(p.parts) & {"__pycache__", ".git", "backups", "logs", "dist", "tmp", ".venv"}:
        return False
    if p.name in ("Benjamin-2027-Engineering.zip", "Engineering-SHA256.txt"):
        return False
    if source == SHELL and p.parts[0] == "media" and len(p.parts) > 2:
        return False
    if p.suffix == ".zip":
        return p.name in {"Benjamin-2027-R20-AC.zip", "Benjamin-2027-R20-AC-Orion-assets.zip",
                          "frames.zip", "zero_steer.zip", "Telemetry.zip", "Diagnostic.zip",
                          "Michigan-AC-telemetry.zip"}
    return p.suffix in CODE | TABLE | {".md", ".wav", ".jpg", ".png", ".npz", ".html", ".kn5", ".lut", ".rto"}


def scrub(s):
    # Raw CAD and onboard recordings are inputs kept by the team. Keep the source hashes.
    s = re.sub(r"\[([^\]]+)\]\(" + URL.pattern + r"\)", r"\1", s, flags=re.I)
    return URL.sub(lambda m: "team CAD export" if ".slack.com" in m[0] else
                   "Orion onboard " + m[0].rsplit("/", 1)[-1], s)


def check_public(data, path):
    for bad in [b".slack.com", b"sharepoint.com", b":\\Users\\", b":\\\\Users", b":/Users/",
                b"@utexas.edu", b"xoxb-", b"ghp_", b"BEGIN PRIVATE KEY", b"github_pat_",
                b"@gmail.com", b"Authorization: Bearer"]:
        if bad in data:
            raise ValueError("Review input before release: " + str(path))


def select(workspace):
    for label in (MODEL, SHELL, *STUDIES):
        prefix = Path("analysis_outputs") / label if label in STUDIES else Path(label)
        origin = workspace / prefix
        if not origin.is_dir():
            raise FileNotFoundError(origin)
        for src in sorted(origin.rglob("*")):
            rel = src.relative_to(origin)
            if not src.is_file() or not allowed(label, rel):
                continue
            if src.is_symlink() or not src.resolve().is_relative_to(origin.resolve()):
                raise ValueError(src)
            yield prefix / rel, src
    for mode in ("ON", "OFF"):
        for name in ("cockpit.png", "drive.csv", "result.json"):
            key = Path("validation") / mode / name
            yield key, HERE / key


def in_repo(p):
    s = p.as_posix()
    if s.startswith("validation/") or "/out/" in s or p.suffix in (".zip", ".kn5"):
        return False
    if p.parts[0] == MODEL:
        return not s.startswith(MODEL + "/results/runs/") and p.name not in ("Validation.html", "install.py")
    if p.parts[0] == SHELL:
        if p.parts[1] == "media":
            return p.name in ("Benjamin.jpg", "cockpit.jpg", "frame-times.png", "side.jpg", "Benjamin-in-AC.wav")
        return p.name not in ("install.py", "test_install.py")
    if p.parts[0] == "analysis_outputs":
        if len(p.parts) > 3 and p.parts[2] in ("runs", "raw", "ac", "replay", "bob", "telemetry"):
            return False
        return p.suffix in CODE | TABLE | {".md"} or p.name in ("page.html", "layout.html")
    return False


def markdown(s, name, tree):
    """Route large offline material and film references to the corresponding release."""
    def rewrite(m):
        bang, label, href = m.groups()
        if href.startswith(("https://", "http://", "#", "mailto:")):
            return m[0]
        f = (tree / name.parent / href.split("#")[0]).resolve()
        if f.is_relative_to(tree) and f.exists():
            return m[0]
        if "/out/assettocorsa/" in f.as_posix() and f.name == "script.lua":
            return "[" + label + "](" + ROOT + "/blob/" + TAG + "/" + MODEL + "/runtime/content/cars/lhre_benjamin27_r20/data/script.lua" + ("#" + href.split("#", 1)[1] if "#" in href else "") + ")"
        if f.name in ("Benjamin-both.mp4", "Benjamin-limit.mp4", "Benjamin-sweep.mp4", "Benjamin-exit.mp4") and "michigan" in f.parts:
            return f"[{label}]({BASE}{f.name})"
        for course in ("michigan", "magione"):
            if course in f.parts and "media" in f.parts:
                return f"[{label} ({course.title()} ZIP)]({BASE}Benjamin-AC-2027-{course.title()}-v{V}.zip)"
        if not f.is_relative_to(tree) or "BobDyn" in f.parts or "r20_mf52_build" in f.parts:
            return label + " (" + chr(96) + href + chr(96) + ", external input)"
        return f"[{label} (engineering ZIP)]({ARCHIVE})"
    header = ("> **Historical engineering record.** These runs used the earlier selectable setup. "
              "For the current two-car installation, use the [versioned player guide](" +
              BASE + "Install-Benjamin-AC-2027-v" + V + ".md). "
              "In the old notation, 0/1/0 means ON and 0/0/0 means OFF. "
              "The [engineering ZIP](" + ARCHIVE + ") retains the complete run folders.\n\n")
    return header + re.sub(r"(!?)\[([^]\n]+)\]\(([^)\n]+)\)", rewrite, s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--export-source", type=Path, help="New empty directory for the Git subset")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    tree = args.export_source.resolve() if args.export_source else None
    if tree:
        tree.mkdir(exist_ok=False, parents=True)
    target = args.out / BUNDLE
    lead = "Benjamin-Engineering/"
    hashes = {}
    docs = {}
    def add(z, key, data):
        n = key.as_posix()
        if n in hashes:
            raise ValueError(n)
        hashes[n] = hashlib.sha256(data).hexdigest()
        entry = zipfile.ZipInfo(lead + n, date_time=(2026, 1, 1, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        method = zipfile.ZIP_STORED if key.suffix in {".npz", ".zip", ".jpg", ".png"} else zipfile.ZIP_DEFLATED
        z.writestr(entry, data, compress_type=method, compresslevel=5)
    with zipfile.ZipFile(target, "w") as z:
        add(z, Path("README.md"), (HERE / "tools/Engineering-archive.md.in").read_bytes())
        for key, src in select(args.workspace.resolve()):
            data = src.read_bytes()
            if key.parts[0] == SHELL and key.suffix in (".json", ".md", ".py"):
                data = scrub(data.decode("utf-8")).encode()
            if key.suffix not in (".npz", ".png", ".jpg", ".kn5", ".wav", ".zip"):
                check_public(data, key)
            if key.suffix == ".zip":
                with zipfile.ZipFile(src) as inner:
                    for i in inner.namelist():
                        if i.startswith(("/", "\\")) or ".." in Path(i).parts:
                            raise ValueError(i)
                        if Path(i).suffix in TABLE | CODE | {".md", ".html"}:
                            check_public(inner.read(i), key)
            add(z, key, data)
            if tree and in_repo(key):
                f = tree / key
                f.parent.mkdir(exist_ok=True, parents=True)
                if key.suffix == ".md":
                    docs[key] = data.decode("utf-8-sig")
                f.write_bytes(data)
        add(z, Path("SHA256SUMS.txt"), "".join(f"{h}  {n}\n" for n, h in sorted(hashes.items())).encode())
    for key, s in docs.items():
        (tree / key).write_bytes(markdown(s, key, tree).encode())
    with zipfile.ZipFile(target) as z:
        for key, h in hashes.items():
            if hashlib.sha256(z.read(lead + key)).hexdigest() != h:
                raise ValueError(key)
    print("Verified", len(hashes), "engineering files,", target.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
