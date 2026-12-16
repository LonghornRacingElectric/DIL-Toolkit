# 2027 · Assetto Corsa DIL

[**Both cars · v1.1.0 ZIP**](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.1.0/Benjamin-AC-2027-v1.1.0.zip) · [**Install with Codex**](downloads/Install-Benjamin-AC-2027-v1.1.0.md) · [Checksums](downloads/SHA256SUMS.txt) · [Driving tests and calibration](validation/v1.1.0/README.md)

Select **2027 | Correlation OFF** first for AC's native chassis timing. Then try **2027 | Correlation ON** with the same wheel profile, track and setup. You drive both cars. The ZIP includes both entries, a dynamics pad, a shared sound app, a backup installer and an optional read-only wheel check. It contains no scripted driver.

![2027 on the LHRe dynamics pad in Assetto Corsa](engineering/Benjamin-AC-2027-Orion/media/Benjamin.jpg)

## Get on track

1. Save the [v1.1.0 guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.1.0/Install-Benjamin-AC-2027-v1.1.0.md) on the rig. It can download and check the ZIP. Follow the [installation guide](downloads/Install-Benjamin-AC-2027-v1.1.0.md). Use the backup and replacement option for older versions. The car IDs stay the same. Your AC wheel, keyboard and VR profiles stay separate.
2. Use the original 64-bit Assetto Corsa with Custom Shaders Patch and extended physics. The tests used CSP **0.2.11 build 3465**. In Content Manager select **Drive → Practice**. Search for **2027** under **LHRe**. Start on **LHRe | 2027 Dynamics Pad** with dry conditions, no opponents and the cockpit camera.
3. Under **Setup → Driver**, check **Pedals 0** and **Mirror right R20 1**. Both cars default to these settings. An older saved setup can override them. Look for **PAIR** on the dash. Shift up once from N to D. Start with a gentle steering and pedal check. The front tires can still lock, and the rear tires can still break away under power.
4. Confirm **CORR OFF** or **CORR ON** on the dash. A persistent **CHECK CSP** means the physics script has not reported in. The car selection fixes the correlation setting.

| AC entry | Steering and inertia |
|---|---|
| **2027 \| Correlation OFF** | Native AC rack timing and diagonal sprung-body inertia. |
| **2027 \| Correlation ON** | A 9.5 ms steering lead limited to 3° at the handwheel and the 2027 sprung-body inertia cross terms. |

Both retain AC's contact loads and full wheel-center yaw inertia. This version removes the earlier body-frame force, pitch-related normal-load adjustment and 60% cancellation of hub yaw inertia. [See the handling tests](validation/v1.1.0/README.md) for the reason.

| Pedals | Accelerator | Full brake torque as a fraction of the earlier direct setup |
|---|---|---|
| **0** · default | Progressive. The request is 0.30p + 0.70p² for pedal travel p from 0 to 1. | 45% |
| **1** · practice | 65% cap and a launch ramp. | 34% |
| **2** · linear | Direct request for comparisons. | 45% |

The throttle map leaves full authority at full pedal in 0 and 2. Drive torque tapers to zero at **75 mph**. A downhill run can exceed the limit. The limiter applies no brakes. The dashboard displays km/h. Keep the physical wheelbase at a low test setting until the operator confirms force direction and strength.

## What you are driving

The 2027 model uses the Fv43 / Rv60 double wishbones, 1,549.4 mm wheelbase, 257.64 kg nominal mass with driver, 46% front weight, medium front bar and no rear bar. AC handles the suspension, rigid body, contact geometry and vertical tire loads. The [physics script](runtime/content/cars/lhre_benjamin27_r20/data/script.lua) supplies planar tire forces, transient slip, aligning moments, rolling resistance, electric torque, braking and the clutch differential.

- **Steering** uses the front R20 aligning moments and the native AC rack. The car-specific multiplier is 6. The profile, global gain and per-car saved gains remain under the operator's control.
- **Tires** use the 16-inch Hoosier 43075 R20 on a 7-inch rim at 12 psi for lateral and moment data. Longitudinal and combined slip use the 18-inch 43100 R20 donor. The 0.622543713 road factor is applied once. The model mirrors the right tires by default. The actual mounting orientation, extreme slip and recovery require physical checks. There is no temperature, pressure growth or wear evolution in this fit.
- **Road load** uses an effective rolling coefficient of 0.0245 and a wingless body CdA of 0.60 m² with zero downforce. These are Orion-based estimates. No 2027 coastdown or isolated R20 rolling measurement was available.
- **Drive** retains the 3.31 reduction, 80 kW electrical cap, 6,500 rpm shaft guard, passive limited-slip differential and AC driveline compensation. There is no regen, scripted yaw damping or slip-based torque intervention.
- **Appearance and sound** use Grey and Computa's Orion geometry at 58,901 / 27,280 / 7,979 triangles across three detail levels. The visible wings contribute no aero forces. Seven Orion samples follow motor speed and load. The shell, eye position and sound are approximations. [Desktop timing and VR limits](engineering/Benjamin-AC-2027-Orion/reports/performance.md)

## Earlier BobSim comparison

The [15 paired maneuvers](correlation/README.md) used the old zero-drag, linear, unmirrored model and its original correction settings. Those errors and the chart below describe that earlier configuration. They do not establish v1.1.0 agreement with BobSim or the physical 2027 car. The [historical calibration](engineering/Benjamin-AC-2027/docs/Calibration.md) and the [v1.1.0 changes](validation/v1.1.0/README.md) record the differences.

![Earlier power pickup comparison showing tire slip and rear axle load](correlation/03-Power-exit.png)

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
- [Build and test](BUILD.md) explains how the [pair builder](tools/pair.py) derives both entries from [one checked runtime source](runtime/). The source folder alone contains a single selectable car. Use the release ZIP to install the pair.
- [Run manifest](runtime.sha256) pins the source files. [Versioned downloads](downloads/) include the two-car ZIP and the matching external handoff guide. The two-car DIL has its own version sequence.
