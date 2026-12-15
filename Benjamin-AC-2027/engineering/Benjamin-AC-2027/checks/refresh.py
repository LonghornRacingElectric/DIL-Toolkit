"""Update a temporary lab instance, refuse to overwrite any other car."""

from session import *
import physics, car


def refresh():
    x = read()
    assert not sessions()
    assert DEST.is_dir() and not DEST.is_junction() and not DEST.is_symlink()
    assert x["car"] == ID and not x["clean"]
    physics.main()
    car.main()
    for src, dst in [(CAR, DEST), (TRACK, ROAD)]:
        assert not dst.is_symlink() and not dst.is_junction()
        assert dst.resolve() in [
            GAME.resolve() / "content/cars" / ID,
            GAME.resolve() / "content/tracks" / PAD,
        ]
        if dst.exists():
            assert (dst / (dst.name + ".kn5")).exists() and sha(dst / (dst.name + ".kn5")) == sha(
                src / (dst.name + ".kn5")
            )
            safe = Path(x["backup"]) / ("old-" + uuid.uuid4().hex[:7] + "-" + dst.name)
            assert not safe.exists() and safe.resolve().parent.parent == LOG.resolve()
            dst.rename(safe)
        shutil.copytree(src, dst)
    if not x.get("driver"):
        p = DEST / "data/script.lua"
        put(p, p.read_text(encoding="utf8") + "\n" + (ROOT / "checks/capture.lua").read_text())
    put(
        APP / APP_LUA.name,
        APP_LUA.read_text() + '\nfunction script.windowMain(dt) ui.text("B27 test") end\n',
    )
    config()


if __name__ == "__main__":
    shutdown()
    refresh()
    launch()
