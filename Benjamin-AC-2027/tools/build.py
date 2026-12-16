"""Build the 2027 DIL from an immutable Git tree. Requires Python 3.10+ and Git."""
import argparse
import configparser
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import wave
import zipfile
from pair import paired

HERE = Path(__file__).resolve().parents[1]
CAR = "content/cars/lhre_benjamin27_r20/"
PAD = "content/tracks/lhre_benjamin27_lab/"
APP = "apps/lua/Benjamin27Audio/"
FILES = ("VERSION", "runtime.sha256", "tools/Install-Benjamin.ps1", "tools/Install.md.in", "tools/Check-2027Wheel.ps1")
SHA = lambda b: hashlib.sha256(b).hexdigest()


def require(test, why):
    if not test:
        raise ValueError(why)


def git(*args, data=None):
    return subprocess.run(["git", "-C", str(HERE), *args], input=data,
                          stdout=subprocess.PIPE, check=True).stdout


def inputs(revision):
    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    entries = git("ls-tree", "-rz", commit, "--", "runtime", *FILES)
    names = {}
    for item in entries.rstrip(b"\0").split(b"\0"):
        meta, filename = item.split(b"\t", 1)
        mode, kind, oid = meta.split()
        require(mode in (b"100644", b"100755") and kind == b"blob", "Unexpected Git entry")
        name = filename.decode("ascii")
        require(re.fullmatch(r"[A-Za-z0-9_./-]+", name) and ".." not in name, name)
        names[name] = oid
    batch = io.BytesIO(git("cat-file", "--batch", data=b"\n".join(names.values()) + b"\n"))
    files = {}
    for name, expected in names.items():
        oid, kind, size = batch.readline().split()
        require(oid == expected and kind == b"blob", name)
        files[name] = batch.read(int(size))
        require(batch.read(1) == b"\n", "Git blob length mismatch")
    return commit, files


def validate(payload, sums):
    require(len(payload) == len(set(k.lower() for k in payload)), "Filename collision")
    require(all(k.startswith((CAR, PAD, APP)) for k in payload), "Unexpected destination")
    hashes = {k: SHA(payload[k]) for k in sorted(payload)}
    recorded = "".join(f"{v}  {k}\n" for k, v in hashes.items()).encode()
    require(sums == recorded, "Runtime differs from runtime.sha256. Audit and test changed assets first.")
    for name in ("collider.kn5", "ui/ui_car.json", "skins/27_ember/ui_skin.json",
                 "skins/27_ember/preview.jpg", "extension/dashboard.lua", "data/script.lua"):
        require(payload[CAR + name], name)
    require(payload[PAD + "lhre_benjamin27_lab.kn5"][:6] == b"sc6969", "Invalid pad model")
    require(payload[PAD + "data/surfaces.ini"] and payload[PAD + "ui/ui_track.json"], "Pad")
    for name, data in payload.items():
        if name.endswith(".kn5"):
            require(data[:6] == b"sc6969", name)
        if name.endswith(".json"):
            json.loads(data)
        if not name.endswith(".ini"):
            continue
        for ref in re.findall(r"(?im)^\w+\s*=\s*([\w.-]+\.(?:lut|rto|kn5|lua))\s*$",
                              data.decode("utf-8-sig")):
            base = CAR if ref.endswith(".kn5") else name.rpartition("/")[0] + "/"
            require(payload.get(base + ref), f"Missing {ref} for {name}")

    def ini(name):
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_string(payload[CAR + "data/" + name + ".ini"].decode("utf-8-sig"))
        return cfg

    require(ini("car")["HEADER"]["VERSION"] == "extended-2", "CSP physics")
    tyres = ini("tyres")
    require(tyres["COMPOUND_DEFAULT"]["INDEX"] == "0", "R20 default")
    for axle in ("FRONT", "REAR"):
        t = tyres[axle]
        require(t["NAME"] == "R20 Hybrid 12 psi" and t.getfloat("PRESSURE_STATIC") == 12, axle)
        for axis, ref in [("X", 1.3200447819), ("Y", 1.5204288783)]:
            require(abs(t.getfloat("D" + axis + "0") - ref) < 1e-7, "R20 grip reference")
            table = payload[CAR + "data/" + t[f"D{axis}_CURVE"]].decode().splitlines()
            lut = {float(x): float(y) for x, y in (line.split("|") for line in table)}
            require(abs(lut[650] + (lut[675] - lut[650]) * 17/25 - ref) < 1e-5, "R20 LUT at 667 N")
    wing = ini("aero")
    require(wing.sections() == ["HEADER", "WING_0"], "Unexpected aero elements")
    body = wing["WING_0"]
    require(body["NAME"] == "BODY" and body["POSITION"] == "0,0,0", "One centered body")
    require(body.getfloat("CHORD") == body.getfloat("SPAN") == 1, "Reference area")
    require(body.getfloat("CD_GAIN") == .6 and body.getfloat("CL_GAIN") == 0, "Wingless drag and zero lift")
    for axis, value in (("CD", 1), ("CL", 0)):
        table = payload[CAR + "data/" + body["LUT_AOA_" + axis]].decode().split()
        require(table == [f"{a}|{value}" for a in (-180, 0, 180)], f"Invalid {axis} profile")
    for axle in ("FRONT", "REAR"):
        require(all(tyres[axle].getfloat("ROLLING_RESISTANCE_" + k) == 0
                    for k in ("0", "1", "SLIP")), "Avoid double-counting tire drag")
    require(ini("car")["CONTROLS"].getfloat("FFMULT") == 6, "Car-specific steering gain")
    physics = payload[CAR + "data/script.lua"]
    require(physics.count(b"ac.addHubForce2(i,cp,cf,false,1)") == 2 and
            b"frontMoment(i,w,nrm,moment)" in physics and b"ac.setSteeringFFB(" not in physics,
            "Steering feedback must include one R20 aligning couple")
    require(b"crr=0.0245," in physics and b"bf+trim+e.rr" in physics and
            b"l.rr*sign(l.w)" in physics and b"r.rr*sign(r.w)" in physics and
            b"ac.awakeCarPhysics()" in physics, "Rolling load and wheel launch")
    setup = ini("setup")
    for i, (key, default) in enumerate([("B27_PEDAL_MODE", 0), ("B27_MATCH", 1), ("B27_PAIRING", 1)]):
        section = setup[f"CUSTOM_SCRIPT_ITEM_{i}"]
        require(section["ID"] == key and section.getint("DEFAULT") == default, "Driver setup")
    for token in (b"w.finalForceMult.x=0", b"function rear(", b"function motor(", b"substeps=24"):
        require(token in payload[CAR + "data/script.lua"], token)
    require(ini("brakes")["DATA"].getfloat("MAX_TORQUE") == 337.5 and
            b"brake_max=337.5," in physics and b"speed_limit_mps=33.528," in physics and
            b"paired=not pair or pair()>=.5" in physics, "Driver limits or default changed")
    require(b"ac.addForce(" not in physics and b"yaw_hubs" not in physics and
            b"frameCorrection(" not in physics and b"progressive_linear_share=0.3," in physics,
            "Unexpected frame force, inertia cancellation or throttle calibration")
    require(b"BACKGROUND=LUA" in payload[APP + "manifest.ini"], "Audio app")
    app = payload[APP + "Benjamin27Audio.lua"]
    require(b"ac.getCarID(0)~='lhre_benjamin27_r20'" in app, "Car audio scope")
    for sample in ("body", "fan", "lift", "low", "overrun", "pull", "top"):
        path = CAR + "extension/orion_" + sample + ".wav"
        with wave.open(io.BytesIO(payload[path]), "rb") as audio:
            require(audio.getnframes() > 0 and audio.getframerate() > 0, path)
    return hashes


def package(source):
    version = source["VERSION"].decode().strip()
    require(re.fullmatch(r"(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}", version), "Invalid VERSION")
    name = "Benjamin-AC-2027-v" + version
    payload = {k[8:]: v for k, v in source.items() if k.startswith("runtime/")}
    validate(payload, source["runtime.sha256"])
    payload = paired(payload, version)
    hashes = {k: SHA(v) for k, v in sorted(payload.items())}
    manifest = (json.dumps(dict(version=version, files=hashes), sort_keys=True, indent=2) + "\n").encode()
    script = source["tools/Install-Benjamin.ps1"].decode("ascii")
    script = script.replace("@VERSION@", version).replace("@DIGEST@", SHA(manifest)).encode()
    guide = source["tools/Install.md.in"].decode().replace("@VERSION@", version)
    guide = guide.replace("@COUNT@", str(len(payload))).replace("@INSTALLER@", SHA(script))
    wheel = source["tools/Check-2027Wheel.ps1"]
    guide = guide.replace("@WHEEL@", SHA(wheel))
    howto = "Install-" + name + ".md"
    files = {"assettocorsa/" + k: v for k, v in payload.items()}
    inside = ("This is the guide inside the package. For a downloaded ZIP, check its digest "
              "against the separate guide on the release page before extracting.")
    files.update({"manifest.json": manifest, "Install-Benjamin.ps1": script, "Check-2027Wheel.ps1": wheel,
                  howto: guide.replace("@CHECKSUM@", inside).encode()})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        for path in sorted(files):
            entry = zipfile.ZipInfo(name + "/" + path, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, files[path])
    content = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        require(z.testzip() is None, "ZIP CRC error")
    guide = guide.replace("@CHECKSUM@", "**ZIP SHA-256** " + chr(96) + SHA(content) + chr(96))
    result = {name + ".zip": content, howto: guide.encode()}
    result["SHA256SUMS.txt"] = "".join(f"{SHA(v)}  {k}\n" for k, v in result.items()).encode()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", default="HEAD")
    p.add_argument("--out", type=Path, default=HERE / "dist")
    p.add_argument("--verify", action="store_true", help="compare committed downloads against the rebuild")
    args = p.parse_args()
    commit, source = inputs(args.revision)
    built = package(source)
    print("Source commit", commit)
    if not args.verify:
        args.out.mkdir(exist_ok=True, parents=True)
    for name, data in built.items():
        if args.verify:
            blob = git("show", commit + ":./downloads/" + name)
            require(blob == data, name + " differs from committed download")
        else:
            (args.out / name).write_bytes(data)
        print(SHA(data), name)


if __name__ == "__main__":
    main()
