"""Live reload of the isolated test script, available on the local rig only."""

from session import *
import assemble


def hot():
    x = read()
    assert x["pid"] in sessions() and not x["driver"] and not x["clean"]
    assert DEST.is_dir() and not DEST.is_junction() and not DEST.is_symlink()
    target = DEST / "data/script.lua"
    assert "Private test rig only" in target.read_text(encoding="utf8")
    put(target, assemble.make() + "\n" + (ROOT / "checks/capture.lua").read_text())
    time.sleep(0.45)


if __name__ == "__main__":
    hot()
