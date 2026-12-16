# 2027 · Assetto Corsa DIL

[**Download both cars · 34 MB ZIP**](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.1/Benjamin-AC-2027-v1.0.1.zip) · [**Install with Codex**](downloads/Install-Benjamin-AC-2027-v1.0.1.md) · [Release files](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/tag/benjamin-ac-v1.0.1) · [Checksums](downloads/RELEASE-SHA256SUMS.txt)

Select one of two entries to drive 2027 with the BobSim correlation corrections on or off. **You control both cars live.** Start with the same wheel profile, the same track and the default setup on each car. Change cars between sessions to compare turn-in, steady steering and power on exit.

![2027 on the LHRe dynamics pad in Assetto Corsa](engineering/Benjamin-AC-2027-Orion/media/Benjamin.jpg)

## Get on track

**Upgrading from v1.0.0?** Follow the backup and replacement steps in the guide. Version 1.0.1 changes the display names to **2027**. Both car IDs stay the same, so AC can still find your saved setups. The physics, meshes and sound samples are unchanged.

Give another Codex agent the [versioned installation guide](downloads/Install-Benjamin-AC-2027-v1.0.1.md) on the simulator PC. The guide includes a copyable prompt, official prerequisite links, checksums, commands and recovery steps. It can fetch the ZIP. A [second copy of the driver ZIP](downloads/Benjamin-AC-2027-v1.0.1.zip) is in this folder.

1. Use the original 64-bit Assetto Corsa with Custom Shaders Patch and extended physics. Testing used CSP **0.2.11 build 3465**. The installer adds both cars, the dynamics pad and a shared audio app. Nightwatch stays separate.
2. Open **Drive → Practice** in Content Manager. Search **2027** under **LHRe**. Select **LHRe | 2027 Dynamics Pad**, dry conditions, no opponents and the cockpit camera.
3. Under **Setup → DRIVER**, set **Pedals = 0** and **Mirror right R20 = 0** for a direct comparison. Shift up once from N to D. Roll into the throttle. With the direct map, a sudden input can spin the rear tires or lock the fronts under braking.
4. Check the status on the dash. Select the other car to change correlation. A saved setup cannot override that choice.

| AC entry | Live dash | What changes |
|---|---|---|
| **2027 \| Correlation ON** | [CORR ON](validation/ON/cockpit.png) | Adds steering lead, effective inertia corrections and forces to approximate the reduced BobSim equations. Retains the existing `lhre_benjamin27_r20` ID. |
| **2027 \| Correlation OFF** | [CORR OFF](validation/OFF/cockpit.png) | Leaves rack timing, chassis inertia and the contact frame to AC. Uses `lhre_benjamin27_r20_off`. |

**Pedals = 1** limits throttle request to 65%, adds a ramp and reduces brake authority to 34%. Allow extra stopping distance. The dash then reads **PRAC ON** or **PRAC OFF**. Leave **Mirror right R20 = 0** to retain the signed fit used for correlation. The optional mirrored mounting reduces launch pull in some tests. A persistent **CHECK CSP** means the display cannot confirm the live physics script.

## What you are driving

Both cars use the 2027 Fv43 / Rv60 double wishbones, 1,549.4 mm wheelbase, 257.64 kg nominal mass with driver, 46% front weight, medium front bar, no rear bar and **zero aero**. AC handles the suspension, rigid body, contact geometry and vertical tire loads. The [custom physics](runtime/content/cars/lhre_benjamin27_r20/data/script.lua) supplies the dry R20 planar forces and aligning moment, transient slip, electric torque, braking and clutch differential. No BobSim process, trajectory, speed target or scripted driver runs in the player package.

- **Tire.** The 12 psi hybrid uses the 16-inch Hoosier 43075 R20 on a 7-inch rim for lateral and moment data. Drive, braking and combined slip use the 18-inch 43100 R20 donor. The road multiplier of 0.622543713 is already applied once. Extreme slip, very light loads, mounting convention and recovery need physical checks. There is no temperature, pressure growth or wear evolution in this fit.
- **Drive.** Both cars retain the 3.31 reduction, 80 kW electrical cap, 6,500 rpm cutoff, passive limited-slip differential and AC driveline compensation. The single rear motor has no regen here. OFF retains these custom models.
- **Appearance and sound.** Grey and Computa provided the team's Orion geometry. It was reduced to 58,901 / 27,280 / 7,979 triangles across three detail levels. Seven samples from Orion onboards follow the simulated motor RPM, load and speed. The shell, eye position and sound are approximations. The visible wings generate no downforce or drag. [Desktop timing and VR limits](engineering/Benjamin-AC-2027-Orion/reports/performance.md)

### Why compare both?

ON advances rapid steering by 9.5 ms with a ±3° limit at the wheel. It approximates inertia cross terms and cancels 60% of the wheel centers' nominal yaw contribution, equivalent to 18.35 kg·m². It adds a road-plane force and a pitch-related correction to hub normal loads. These terms can change the balance and the energy of the simulated car. The [calibration record](engineering/Benjamin-AC-2027/docs/Calibration.md) lists the departures from physical assumptions, caps and discarded trials.

In [15 paired maneuvers](correlation/data/correlation.csv), ON reduced yaw-rate RMS error against the reduced BobSim benchmark in all 15. It reduced individual wheel-load RMS error in only five. The set contains calibration runs. Neither mode has been validated against the physical 2027 car. [Read the comparison and the limits](correlation/README.md) · [See both release cars tested in AC](validation/README.md)

![Power pickup comparison showing tire slip and rear axle load](correlation/03-Power-exit.png)

## Watch the car

The recordings and full engineering archive remain on the [v1.0.0 release](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/tag/benjamin-ac-v1.0.0). Use the links above for the current driver package.

The scripted driver ran the Michigan AutoX ’18 beta in **74.855 s** between timing gates. Peak speed was 129.9 km/h and peak lateral acceleration was 1.31 g. The throttle comparisons come from separate runs. These recordings predate the two fixed car entries and use the earlier correlation-on configuration. The [course](https://www.overtake.gg/downloads/fsae-michigan-autox-18-beta.21013/) is a separate optional download.

| Michigan recording | What to watch |
|---|---|
| [Full lap with telemetry](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-both.mp4) | Cockpit and chase views aligned to the run |
| [At the limit](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-limit.mp4) | The hardest corners in 39 seconds |
| [Six throttle inputs](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-sweep.mp4) | How rear slip changes as the driver adds power |
| [Two corner exits](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-exit.mp4) | Gentle and hard pickups from matched entry conditions |

For offline playback, extract the [Michigan gallery, 1.15 GB](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) or [Magione gallery, 1.85 GB](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) and open the player described in `START-HERE.txt`. The videos are optional.

## Inspect or rebuild

- [Engineering index](engineering/README.md) links the model, generation scripts, CSVs and methods. The [engineering archive, 1.03 GB](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) adds the full runs, interactive reports and historical builds. For driving, use the 34 MB ZIP above.
- [Build and test](BUILD.md) explains how the [pair builder](tools/pair.py) derives both entries from [one checked runtime source](runtime/). The source folder alone contains the historical selectable car. Use the release ZIP to install the pair.
- [Run manifest](runtime.sha256) pins the source files. [Versioned downloads](downloads/) include the two-car ZIP and the matching external handoff guide. This folder and the `benjamin-ac-v1.0.1` tag have their own version sequence.
