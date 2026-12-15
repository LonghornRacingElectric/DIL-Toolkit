"""Build the car and pad from the frozen input files. Never read a game installation."""

from pathlib import Path
import os, sys, hashlib, json, shutil, tempfile, zipfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "tools"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(base):
    return {
        file.relative_to(base).as_posix(): digest(file)
        for file in sorted(base.rglob("*"))
        if file.is_file()
    }


def write():
    if not (ROOT / "assets/preview.jpg").is_file() and "--draft" not in sys.argv:
        raise ValueError("Release builds need the in-game skin preview.")
    with tempfile.TemporaryDirectory(prefix="stage-", dir=OUT) as private:
        stage = Path(private) / "assettocorsa"
        os.environ["B27_CONTENT"] = str(stage / "content")
        import physics, car, audio, model, pad
        from common import CAR, TRACK, ID, PAD

        (ROOT / "results").mkdir(exist_ok=True)
        for action in (physics, car, audio, model, pad):
            action.main()
        tree = manifest(stage)
        assert all(
            key.startswith(("content/cars/" + ID + "/", "content/tracks/" + PAD + "/")) for key in tree
        )
        script = (CAR / "data/script.lua").read_text("utf-8")
        for unsafe in [
            "B27_validation",
            "Lab",
            "SharedNamespace",
            "overrideCarControls",
            "writeMemoryMappedFile",
            "setSteeringFFB(",
        ]:
            assert unsafe not in script
        for path in [
            CAR / "data/car.ini",
            CAR / "data/setup.ini",
            CAR / (ID + ".kn5"),
            CAR / "collider.kn5",
            TRACK / (PAD + ".kn5"),
        ]:
            assert path.stat().st_size > 24
        target = OUT / "assettocorsa"
        old = OUT / "manifest.json"
        if target.exists():
            if target.resolve().parent != OUT.resolve() or target.is_symlink() or target.is_junction():
                raise ValueError("Unrecognized build root")
            content = manifest(target)
            if not old.is_file() or content != json.loads(old.read_text("utf-8")):
                raise ValueError(
                    "Output differs from previous manifest. Preserve your changes before rebuilding."
                )
            target.rename(Path(private) / "prior")
        try:
            stage.rename(target)
        except Exception:
            if (Path(private) / "prior").exists() and not target.exists():
                (Path(private) / "prior").rename(target)
            raise
        old.write_text(json.dumps(tree, indent=2) + "\n", encoding="utf8", newline="\n")
        if "--draft" in sys.argv:
            print("Draft tree ready. No archive written.")
            return
        result = OUT / "Benjamin-2027-R20-AC.zip"
        pack = Path(private) / result.name
        with zipfile.ZipFile(pack, "w") as f:
            for key, hashcode in tree.items():
                x = zipfile.ZipInfo(key, (2026, 12, 14, 0, 0, 0))
                x.external_attr = 0o100644 << 16
                f.writestr(
                    x, (target / key).read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9
                )
        with zipfile.ZipFile(pack) as f:
            assert not f.testzip() and set(f.namelist()) == set(tree)
            for name in tree:
                assert hashlib.sha256(f.read(name)).hexdigest() == tree[name]
        pack.replace(result)
        print(len(tree), "verified payload files;", result.name, result.stat().st_size, digest(result))
        (OUT / "SHA256SUMS.txt").write_text(
            digest(result) + "  " + result.name + "\n", encoding="ascii", newline="\n"
        )


if __name__ == "__main__":
    write()
