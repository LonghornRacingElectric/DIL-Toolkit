"""Check the exported recordings and create standalone offline players."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parents[1]
TAG = "benjamin-ac-v" + (HERE / "VERSION").read_text().strip()
URL = "https://github.com/LonghornRacingElectric/DIL-Toolkit/tree/" + TAG + "/Benjamin-AC-2027"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pack(source, course, output):
    media = source / "media" / course
    reports = source / "reports" / course
    notes = "autox" if course == "michigan" else "drive"
    checks = json.loads((reports / "verification.json").read_text(encoding="utf-8"))
    videos = checks.get("media", checks.get("files"))
    images = checks.get("jpg", checks.get("images"))
    paths = {}
    for key, row in videos.items():
        paths[media / ("Benjamin-" + key + ".mp4")] = row["sha256"]
    for name, row in images.items():
        paths[media / name] = row["sha256"] if isinstance(row, dict) else row
    if set(paths) != set(media.glob("*.mp4")) | set(media.glob("*.jpg")):
        raise ValueError("Unexpected or unverified recording")
    paths[media / "index.html"] = None
    for path in reports.iterdir():
        if path.suffix in (".csv", ".json", ".zip"):
            paths[path] = None
    if course == "michigan":
        expected = json.loads((reports / "archive.json").read_text())
        paths[reports / expected["name"]] = expected["sha256"]
    for path, expected in paths.items():
        if path.is_symlink() or not path.resolve().is_relative_to(source.resolve()):
            raise ValueError(path)
        if expected and digest(path) != expected:
            raise ValueError("Changed recording " + path.name)
    target = output / ("Benjamin-AC-2027-" + course.title() + "-v" + TAG.split("-v")[1] + ".zip")
    lead = "Benjamin-" + course.title() + "/"
    contents = {p.relative_to(source).as_posix(): p for p in paths}
    note = (source / notes / "README.md").read_text(encoding="utf-8")
    note = note.split("## Reproduce locally")[0].split("## Record again")[0]
    def link(m):
        label, href = m.groups()
        if href.startswith(("https://", "#")):
            return m[0]
        dest = (source / notes / href.split("#")[0]).resolve()
        return m[0] if dest in paths else f"[{label}]({URL})"
    note = re.sub(r"\[([^]]+)\]\(([^)]+)\)", link, note)
    if any(k in note.lower() for k in ("users\\", ".slack.com", "sharepoint.com")):
        raise ValueError("Review recording notes")
    contents[notes + "/README.md"] = note.encode()
    contents["START-HERE.txt"] = (
        "Benjamin 2027 | " + course.title() + "\n\n"
        "Extract the full ZIP. Open media/" + course + "/index.html in your browser.\n"
        "Keep the folders together. The recordings show a scripted test in Assetto Corsa.\n"
        "Read " + notes + "/README.md for separate takes, timing and limits.\n"
        "Use the separate driver ZIP to drive the car yourself.\n" + URL + "\n"
    ).encode()
    for dest in re.findall(r'(?:src|href)="([^"]+)"', (media / "index.html").read_text(encoding="utf8")):
        if dest.startswith(("https:", "data:", "#")):
            continue
        name = (media / dest.split("#")[0]).resolve().relative_to(source.resolve()).as_posix()
        if name not in contents:
            raise ValueError("Missing player file " + name)
    index = []
    for name, value in sorted(contents.items()):
        value_sha = digest(value) if isinstance(value, Path) else hashlib.sha256(value).hexdigest()
        index.append(f"{value_sha}  {name}\n")
    contents["SHA256SUMS.txt"] = "".join(index).encode()
    output.mkdir(exist_ok=True, parents=True)
    with ZipFile(target, "w") as z:
        for name, value in sorted(contents.items()):
            entry = ZipInfo(lead + name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            with z.open(entry, "w") as fp:
                if isinstance(value, Path):
                    with value.open("rb") as f:
                        shutil.copyfileobj(f, fp, 1024 * 1024)
                else:
                    fp.write(value)
    with ZipFile(target) as z:
        if z.testzip() or len(z.namelist()) != len(contents):
            raise ValueError("Invalid ZIP")
    print(target.name, len(videos), "videos,", target.stat().st_size, "bytes,", digest(target), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Benjamin-AC-2027-Orion directory with exported media and reports")
    parser.add_argument("out", type=Path)
    opts = parser.parse_args()
    for track in ("michigan", "magione"):
        pack(opts.source.resolve(), track, opts.out)
