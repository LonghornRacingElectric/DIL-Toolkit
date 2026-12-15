> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 | R20 No Aero

**Benjamin supplies the vehicle model.** The team’s Orion CAD provided the body, steering wheel and dash reference. Two Orion onboards supplied the sound. The shell, carbon and burnt-orange No. 27 livery, driver position and sound mix are visual and audio approximations for this DIL.

[Driver ZIP (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Cockpit](media/cockpit.jpg) · [In-game audio](media/Benjamin-in-AC.wav) · [Frame times](reports/performance.md) · [Installed checks](reports/installed.json) · [Rebuild and rollback](Reproduction.md)

![Benjamin 2027 on the LHRe dynamics pad in Assetto Corsa](media/Benjamin.jpg)

## Benjamin at Michigan AutoX

[Watch the timed run and switch cameras (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) · [Full lap with telemetry](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-both.mp4) · [39-second highlights](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-limit.mp4) · [Power on exit](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-exit.mp4) · [Six throttle inputs](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-sweep.mp4)

The scripted driver covered the installed Michigan AutoX ’18 beta in 74.855 s between timing gates. Peak speed was 129.9 km/h and peak lateral acceleration was 1.31 g. The power tests use separate runs. See the [test notes, data and tire limits](autox/README.md) and [recording checks](reports/michigan/verification.json).

## Watch Benjamin at Magione

[Switch cameras and see telemetry (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) · [51-second highlights (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) · [Cockpit (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) · [Chase (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) · [Both views (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) · [Exterior angles (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip)

These are AC practice runs with scripted steering and pedals. The cameras use separate runs aligned at launch. See the [capture method and limits](drive/README.md) and [file checks](reports/magione/verification.json).

## Drive

1. Open **Drive → Practice** in Content Manager. Select **LHRe → Benjamin 2027 | R20 No Aero**. Select the **27 | Benjamin • Carbon & burnt orange** skin.
2. Use **LHRe | Benjamin Dynamics Pad** for a first drive. Select dry, solo practice with CSP and extended physics enabled. The verified version is 64-bit AC with CSP 0.2.11 build 3465.
3. Select the cockpit camera. Shift up once from N to D. The car has a single forward ratio. The default setup uses direct pedals. The **Pedals** setting of **1** limits both accelerator and brake for practice. Allow more stopping distance.
4. For comparisons use the shipped **DRIVER** settings. Set **Pedals** to **0**, **BobSim correlation** to **1** and **Mirror right R20** to **0**. See the [original driver guide](../Benjamin-AC-2027/README.md) for controls and limits.

The zip contains both `apps` and `content`. The **Benjamin 27 Audio** app loads with CSP and checks the player’s car ID. It needs no standalone program or in-session window. Keep **Car Components** and **Engine** audible. Changes to saved engine and transmission gains take effect on the next session. No native engine bank is included.

## What changed

| Area | How this version works | Limit |
|---|---|---|
| Dynamics | The 2027 Fv43 / Rv60 suspension, mass, inertia, R20 hybrid at 12 psi, motor and differential retain the existing Benjamin calibration. | The visible wings produce no simulated aero. The earlier optional correlation forces remain available. |
| Driver view | The wheel, live dash, mirrors and camera fit the new shell. The driver’s eye moved up 40 mm and forward 263 mm in the graphics frame. | The eye point needs a measurement in Benjamin. The view can change perceived speed and steering response. |
| Exterior | The hubs follow Benjamin’s track widths and 1.5494 m wheelbase. Tire graphics use a 200.82 mm radius and 190.5 mm width. The native AC tire shader handles speed blur. | The body and wing overhangs follow Orion. The earlier collision hull remains in place. Exposed suspension links stay fixed to the body as wheels move. |
| Audio | Seven real recordings blend with Benjamin’s motor speed, controller torque, pedals and road speed. | The mix and pitch mapping are estimates. No Benjamin acoustic observation or loudness calibration was available. |

The [physics file comparison](reports/physics.json) lists the changed paths. Only `DRIVEREYES` and `BONNET_CAMERA_POS` changed in `data/car.ini`. The collision, tire, engine, drivetrain, suspension, R20 tables and physics Lua files match the earlier car byte for byte. The [calibration log](../Benjamin-AC-2027/docs/Calibration.md) documents its steering lead, yaw correction and extra forces. This release adds no force or torque corrections.

Across [five runs with zero commanded steering (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip), two with the earlier car and three with the new one, all five traveled about 3.08 m right by 75 m. The largest spread at that distance was 1.6 mm. This confirms that the existing pull persists for this input. The scripts used a 59% initial throttle hold, followed by a speed-dependent ramp. The earlier 65% benchmark used a different input. Use the AC session clock (`sim_ms`) for the data in these traces. The host clock recorded multiple rows per tick.

## Graphics and VR

The main model from Grey’s thread contained 22,902,156 triangles counting placed instances. The build uses the separate wheel and dash exports as well. It limits hidden geometry, reduces mesh density and combines parts that share a material and transform. The cockpit and front suspension get more detail.

| AC distance | Full model triangles | Mesh sections |
|---|---:|---:|
| Under 18 m | 58,901 | 39 |
| 18 to 55 m | 27,280 | 38 |
| 55 to 2,500 m | 7,979 | 23 |

The nominal near driver view contains 53,826 triangles across 28 sections. The earlier concept had 19,456 across 61. These counts exclude pilot and low-resolution cockpit meshes. Render passes and visibility affect actual draw calls. [Independent KN5 readback](reports/kn5.json) · [Part reduction](reports/reduction.csv) · [Source hashes](reports/geometry_sources.json) · [Missing CAD records](reports/orion_missing_geometry.csv)

For high render resolutions, start the headset check at **2× MSAA**. The saved Oculus profile still uses **8×**. The [desktop comparison](reports/performance.md) includes a reduced 32,438-triangle trial. Desktop frame times exclude headset tracking, both-eye rendering and compositor load. Check headset timing with your usual track, mirrors and resolution before increasing MSAA.

[Side](media/side.jpg) · [Rear (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [View from the hoop (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip)

## Sound and validation

The COTA driveday onboard supplies low speed, pull, lift, rolling noise and a steady fan-like layer. The UTA autocross onboard supplies faster drive and overrun. The fastest GPS samples in the analyzed intervals were 52.6 and 96.1 km/h. At higher speeds the sound relies on pitch extrapolation. The clip choices infer load from speed change and sound. No synchronized torque measurement was available.

The [12.37-second AC capture](media/Benjamin-in-AC.wav) follows a launch, acceleration, lift and braking. The preview has a constant level increase and short end fades. In the recorded drive, 97.7% of 479 analyzed windows above 650 rpm had a local spectral peak within 5% of the selected motor order. This checks that pitch follows the simulator. It cannot establish how Benjamin sounds on track.

[Source cuts and hashes](reports/sample_sources.json) · [Playback measurements](reports/ac_audio.json) · [Pitch trace](reports/ac_pitch.csv) · [Lua audio settings and positions](reports/ac_audio_events.csv) · [Installed drive trace](reports/installed_sweep.csv)

The package contains the derived car and audio assets, a dedicated sound app and the unchanged dynamics pad. Raw footage, GPS data, source CAD, test drivers and captured session logs stay outside the driver package.
