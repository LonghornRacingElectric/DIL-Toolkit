"""Derive the two player cars from a single tested 2027 payload."""
import configparser
import json
import re

ON_ID = "lhre_benjamin27_r20"
OFF_ID = ON_ID + "_off"
CAR = "content/cars/" + ON_ID + "/"
SECOND = "content/cars/" + OFF_ID + "/"
APP = "apps/lua/Benjamin27Audio/"
PAD = "content/tracks/lhre_benjamin27_lab/"


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}")
    return text.replace(old, new)


def variant(files, enabled, version):
    mode = "ON" if enabled else "OFF"
    car_id = ON_ID if enabled else OFF_ID
    car = {k[len(CAR):].replace(ON_ID, car_id): v for k, v in files.items() if k.startswith(CAR)}

    def read(path):
        return car[path].decode("utf-8-sig").replace("\r\n", "\n")

    # Pin the switch inside the physics callback's scope. A saved setup cannot override it.
    lua = once(read("data/script.lua"), "local mode=ac.getScriptSetupValue('B27_MATCH')\n", "")
    lua = once(lua, "local matching=true", "local matching=" + str(enabled).lower())
    lua = once(lua, "  if not mode then mode=ac.getScriptSetupValue('B27_MATCH') end\n"
                    "  matching=not mode or mode()>=.5\n",
               "  ph.controllerInputs[26]=27  -- Live 2027 physics, used only for status.\n")
    car["data/script.lua"] = lua.encode()
    setup = read("data/setup.ini")
    prefix, rest = setup.split("[CUSTOM_SCRIPT_ITEM_1]")
    removed, pairing = rest.split("[CUSTOM_SCRIPT_ITEM_2]")
    if "ID=B27_MATCH" not in removed or "ID=B27_PAIRING" not in pairing:
        raise ValueError("Unknown setup layout")
    car["data/setup.ini"] = (prefix + "[CUSTOM_SCRIPT_ITEM_1]" +
                             once(pairing, "POS_Y=2", "POS_Y=1")).encode()
    label = "Correlation " + mode
    cfg = once(read("data/car.ini"), "SCREEN_NAME=LHRe 2027 R20",
               "SCREEN_NAME=LHRe 2027 R20 " + label)
    car["data/car.ini"] = once(cfg, "SHORT_NAME=2027", "SHORT_NAME=2027 " + mode).encode()
    car["data/lods.ini"] = read("data/lods.ini").replace(ON_ID, car_id).encode()
    ui = json.loads(car["ui/ui_car.json"])
    ui["name"] = "2027 | " + label
    ui["version"] = version
    ui["description"] = (
        "BobSim correlation " + mode + ". " +
        ("Steering lead and inertia cross terms active. " if enabled else
         "Native rack timing and diagonal body inertia. ") +
        "Live driver controls. Both cars use the same custom R20, electric drive and "
        "limited-slip differential. " + ui["description"])
    ui["tags"] = list(dict.fromkeys([*ui.get("tags", []), "2027", label, "R20"]))
    car["ui/ui_car.json"] = (json.dumps(ui, sort_keys=True, indent=2) + "\n").encode()

    # Read the actual physics outputs, not the UI name. Never display OFF for a missing script.
    dash = read("extension/dashboard.lua")
    before, after = dash.split("  local driverMode='B27 / R20'\n")
    _, after = after.split("    -- Four slip lamps", 1)
    dash = before + """  local driverMode='CHECK CSP'
  if telemetry and telemetry.scriptControllerInputs[26]==27 then
    local mode=telemetry.scriptControllerInputs[20]>.5 and 'ON' or 'OFF'
    local pedals=telemetry.scriptControllerInputs[18]
    driverMode=(pedals==1 and 'PRAC ' or pedals==2 and 'LIN ' or 'CORR ')..mode
    -- Four slip lamps""" + after
    dash = once(dash, "    if telemetry.scriptControllerInputs[18]>.5 and telemetry.scriptControllerInputs[20]<.5 then\n"
                      "      driverMode='PRACT. RAW'\n    end\n", "")
    car["extension/dashboard.lua"] = dash.encode()
    return car


def paired(files, version):
    result = {k: v for k, v in files.items() if not k.startswith(CAR)}
    for prefix, enabled in [(CAR, True), (SECOND, False)]:
        result.update({prefix + k: v for k, v in variant(files, enabled, version).items()})

    filename = APP + "Benjamin27Audio.lua"
    app = files[filename].decode()
    app = once(app, "if ac.getCarID(0)~='lhre_benjamin27_r20' then return end",
               "local carID=ac.getCarID(0)\n"
               "if carID~='lhre_benjamin27_r20' and carID~='lhre_benjamin27_r20_off' then return end")
    app = once(app, "..'/lhre_benjamin27_r20/extension/'", "..'/'..carID..'/extension/'")
    app = once(app, "if not ph then return end", "if not ph or ph.scriptControllerInputs[26]~=27 then return end")
    app = once(app, "local printed = false", "local printed,reported = false,false")
    app = once(app, "  if ph then\n", """  if ph then
    if not reported and ph.scriptControllerInputs[26]==27 then
      local mode=ph.scriptControllerInputs[20]>.5 and 'ON' or 'OFF'
      ac.log('Benjamin27 physics '..carID..' correlation '..mode)
      reported=true
    end
""")
    result[filename] = app.encode()
    validate_pair(result)
    return result


def validate_pair(payload):
    def extract(prefix, car_id):
        return {k[len(prefix):].replace(car_id, ON_ID): v for k, v in payload.items()
                if k.startswith(prefix)}

    on, off = extract(CAR, ON_ID), extract(SECOND, OFF_ID)
    if json.loads(payload[PAD + "ui/ui_track.json"])["name"] != "LHRe | 2027 Dynamics Pad":
        raise ValueError("Incorrect pad name")
    if b"NAME=2027 Audio" not in payload[APP + "manifest.ini"].splitlines():
        raise ValueError("Incorrect app name")
    if on.keys() != off.keys():
        raise ValueError("Unpaired files")
    differences = {k for k in on if on[k] != off[k]}
    expected = {"data/car.ini", "data/lods.ini", "data/script.lua", "ui/ui_car.json"}
    if differences != expected:
        raise ValueError(f"Unexpected differences between cars: {differences ^ expected}")
    normalized = off["data/script.lua"].replace(b"local matching=false", b"local matching=true")
    if normalized != on["data/script.lua"] or b"local matching=false" not in off["data/script.lua"]:
        raise ValueError("Physics must differ only in the correlation flag")
    for folder, car, mode in [(CAR, on, "ON"), (SECOND, off, "OFF")]:
        for f in ("data/setup.ini", "data/script.lua"):
            if b"B27_MATCH" in car[f]:
                raise ValueError("Setup could change the correlation flag")
        ui = json.loads(car["ui/ui_car.json"])
        if ui["name"] != "2027 | Correlation " + mode or "2027" not in ui["tags"]:
            raise ValueError("Incorrect car name or search tag")
        info = car["data/car.ini"].decode().splitlines()
        if ("SCREEN_NAME=LHRe 2027 R20 Correlation " + mode not in info or
                "SHORT_NAME=2027 " + mode not in info):
            raise ValueError("Incorrect in-session car name")
        if not json.loads(car["skins/27_ember/ui_skin.json"])["skinname"].startswith("27 | 2027 "):
            raise ValueError("Incorrect skin name")
        for name in re.findall(r"(?m)^FILE=(.+)$", car["data/lods.ini"].decode()):
            if not payload[folder + name].startswith(b"sc6969"):
                raise ValueError("Missing model " + name)
        setup = configparser.ConfigParser(interpolation=None)
        setup.read_string(car["data/setup.ini"].decode())
        expected = [("B27_PEDAL_MODE", 0, 2), ("B27_PAIRING", 1, 1)]
        for j, (key, default, maximum) in enumerate(expected):
            section = setup[f"CUSTOM_SCRIPT_ITEM_{j}"]
            if (section["ID"], section.getint("DEFAULT"), section.getint("MAX")) != (key, default, maximum):
                raise ValueError("Both cars require progressive pedals and mirrored R20 defaults")
    for name in ("data/car.ini", "data/lods.ini"):
        if off[name].replace(OFF_ID.encode(), ON_ID.encode()).replace(b" OFF", b" ON") != on[name]:
            raise ValueError("Unintended chassis or LOD difference")
