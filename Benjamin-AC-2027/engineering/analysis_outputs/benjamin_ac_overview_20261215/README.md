> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 | What runs in Assetto Corsa

**The R20 tire forces, limited-slip differential and electric drive run in a custom Lua physics script. AC solves the moving car and the vertical tire loads.** The default setup also adds steering lead, forces and torques to match the reduced BobSim reference. That extra layer changes what the driver feels. You can turn it off independently of the R20, motor and differential.

[Driver guide](../../Benjamin-AC-2027/README.md) · [Calibration log](../../Benjamin-AC-2027/docs/Calibration.md) · [Installed build source](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua) · [Validation viewer (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Paired on/off results](correlation.csv)

## How AC and the script share the physics

1. AC moves the body, suspension and hubs. It solves road contact and vertical tire compression. Each wheel supplies its load, orientation, ground normal, velocity and angular speed.
2. [The wheel code](../../Benjamin-AC-2027/src/vehicle.lua) calculates the local road speeds and inclination. It keeps longitudinal and lateral deformation states for each tire. They delay force buildup during changes in steering, braking or drive.
3. [The R20 model](../../Benjamin-AC-2027/src/r20.lua) evaluates the MF5.2 equations. The script sets both native planar force multipliers to zero. It supplies the R20 drive/braking force and cornering force as final offsets. It subtracts the previous native aligning moment and applies the R20 replacement at each hub. It omits overturning and rolling moments from the chassis loads, as in this benchmark. The native tire files still set radius, vertical rate and damping.
4. The script disables the native combustion torque, clutch torque capacity and differential locking. It calculates the electric motor output, wheel spin, braking and clutch transfer. The longitudinal tire and spin calculations use 24 substeps per 3 ms AC step. It sends separate torques to the two rear wheels. The underlying chassis still advances at the AC rate.
5. In the shipped setup the script corrects steering demand and applies extra forces and a body torque at the start of each update. It uses current and recent simulated states. There is no live BobSim process, trajectory replay, yaw target or per-corner tuning table. A separate test rig generated the scripted inputs for validation. The driving package requires AC with Custom Shaders Patch extended physics. Testing used CSP 0.2.11.0.

## Physical configuration and approximations

| System | Model in the DIL | Important limitation |
|---|---|---|
| Body | 257.640 kg with driver, 226.796 kg sprung, 7.711 kg at each hub, 46% front, 54% rear. Nominal CG height 292.1 mm. Zero aero drag and downforce. | AC uses an equivalent body inertia box and hub masses. The point-mass reconstruction puts the CG near 291.0 mm. Some [vehicle inputs](../../Benjamin-AC-2027/inputs/vehicle.json) carry over from earlier hardware. |
| Linkage | 2027 Fv43 / Rv60 double wishbones, 1,549.4 mm wheelbase, 1,270 / 1,219.2 mm tracks. Steering lock ±120° and nominal ratio 4.227 near center. | AC uses transformed suspension points. Effective spring and damper rates replace the rocker motions. No chassis twist or flexible joints. |
| Springs and damping | Front/rear wheel rates 16.38 / 23.16 N/mm, damping 1,470 / 1,915 N·s/m. Medium front bar, no rear bar. | Linear, symmetric damping. Bump stops and travel limits are estimates. |
| Tires | Round 9 Hoosier 43075 R20, 16×7.5-10 on a 7-inch rim at 12 psi. 200.82 mm unloaded radius, 121.3 N/mm vertical rate. | The 16-inch tire supplies lateral and moment data. Drive, braking and combined slip use the 18-inch 43100 R20 donor. Fixed dry fit. No temperature, wear or pressure evolution in the custom force law. |
| Motor | Rear drive, 3.31 single reduction, 80 kW electrical limit, 96% motoring efficiency plus speed-dependent loss, 2 ms response, 219.6 N·m current ceiling and 6,500 rpm cutoff. | No energy depletion, voltage sag, sustained thermal derating or regen. |
| Differential | A passive clutch LSD responds to rear wheel speed difference and axle torque after rotor acceleration. The capacity starts at 20 N·m plus one half of absolute input torque times 0.35 on drive or 0.15 on coast. It uses a 1 rad/s transition, 0.85 kinetic ratio and a small viscous term. | Those coefficients determine locking capacity. They do not set a fixed torque split. Shaft inertias are included with rigid shafts. No compliant shaft oscillation or backlash. |
| Brakes and controls | 1,500 N·m combined at full direct input, 84% front. No ABS, traction control or stability control in this car. Native FFB with gain 3. | No measured hydraulic or steering-effort calibration. Steering hardware and VR position need driver-specific checks. |

The [source record](../../Benjamin-AC-2027/inputs/source.json) applies the 0.622543713 road factor once to four peak-force coefficients. There is no further front or rear grip multiplier to tune balance. Below 197 N the force fades with load. At excessive slip the force direction blends toward sliding and the aligning moment fades. Low-speed regularization, native drag cancellation, loaded-radius compensation and correction of AC's extra 0.04 kg·m² axle inertia remain active in both modes.

## What the BobSim correlation switch actually changes

| Correction | What the shipped script does | Why it matters |
|---|---|---|
| [Steering lead](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua#L555) | Adds 9.5 ms of filtered steering-rate lead, limited to ±3° at the handwheel. | Advances transient rack demand. The correction decays when the driver holds the wheel still. |
| [Inertia torque](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua#L538) | Approximates the sprung inertia cross terms and cancels 60% of the wheel centers’ nominal yaw contribution. The combined correction is limited to 120 N·m. | The yaw subtraction is equivalent to 18.35 kg·m² at nominal geometry. It can make the car rotate more easily. This is 60% of the hub contribution only. |
| [Road-plane force](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua#L483) | Applies a force near the combined CG along the projection of body up onto the road, capped at 4% of vehicle weight, about 101 N. | It changes acceleration and load transfer and can add or remove energy. In a steady 16 m/s left turn at 18° handwheel, it applied about 53 N outward. |
| [Hub force](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua#L509) | Applies the pitch-related projection of longitudinal tire force along the road normal. Each term is clipped at ±45 N before weighting by sprung fraction and fade. | It changes the normal loads under acceleration and braking. It averaged 5.42 N upward across the 12 studied throttle pickups. |

The release omits the lateral projection into the hub normals, the static 18.75 N·m pitch couple and full wheel-center yaw cancellation. Those were development trials. The later analysis also exchanged loads between simulations for diagnosis. None of the load swaps run in the driver car.

### Does it help?

I checked all 15 archived AC maneuvers with a matching correlation-off recording. With the switch enabled, yaw-rate RMS error versus reduced BobSim decreased in **15 of 15**. Individual wheel-load RMS error decreased in **5 of 15**. The median paired changes were −0.489°/s and +0.586 N respectively. The 15 tests include related variants and prior calibration runs.

| Example | Yaw-rate RMS off → on | Wheel-load RMS off → on |
|---|---:|---:|
| Slalom at 0.78 Hz | 1.577 → 0.169°/s | 17.34 → 8.73 N |
| Slow left steering ramp | 0.711 → 0.315°/s | 22.56 → 23.32 N |
| 35% throttle in a right turn | 6.154 → 3.188°/s | 14.34 → 14.94 N |

In that right turn the rear-led rotation marker occurred 0.828 s after pedal pickup in BobSim. AC reached it at 0.921 s with correlation enabled and 1.131 s with it disabled. This event test uses each individual run's valid window. The RMS comparisons stop at the shared scoring cutoff, which is earlier for this case. Changing the switch changes the entire correction package. These results cannot isolate the effect of the differential or a single correction.

[Recalculate](compare.py) with `python compare.py` in this directory. It checks both study manifests, the car script hash, setup flags, matching commands, contiguous samples and the four correction channels. It reconstructs AC yaw rate in world vertical and compares each wheel to the same reference wheel. It checks 9,872 scored instants spaced 6 ms apart against both archived score tables. Peak applied magnitudes use the underlying 3 ms samples over the same windows. The signed change columns in [correlation.csv](correlation.csv) are on minus off. This script only reads recordings and writes that CSV.

## What the validation supports

- **Same tire state.** Across 56,383 in-range wheel samples at or above 3 m/s, the [force check](../../Benjamin-AC-2027/results/scores/contact.json) found RMS differences of 0.070 N longitudinal and 0.018 N lateral. This tests implementation. Outside the load or slip limits those errors grew to 63 and 111 N.
- **Same differential inputs.** The locking functions agreed to numerical precision on 314,082 input pairs. Different wheel speeds in a turn still generate different locking torques. [Differential and load swaps](../benjamin_power_cause_20261215/README.md)
- **Whole car.** Both simulations understeered at their steady peaks. AC sustained 0.017–0.021 g more across both directions at 10, 16 and 22 m/s. The inside front dropped below the fit's 197 N limit at every peak. [99 time histories and 144 held turns (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip)
- **Power oversteer.** At 0.966 s in the 36% left pickup, AC carried 74 N more rear load and reached 2.73° outward sideslip versus 5.86° in BobSim. Giving BobSim only the AC rear loads at the tire equations yielded 2.64°. This diagnostic breaks part of the suspension feedback. [Inspect the 12 cases (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip)
- **Benchmark limits.** The reduced Python model shows apparent support from lateral tire force, roughly 46 N at 1 g. A separate pitch imbalance leaves about 12 N too little on the rear axle at rest. AC tracks the independent total and static checks more closely. Neither establishes the real left/right split. The full BobLib/Modelica vehicle was outside this comparison. [Vertical balance](../benjamin_vertical_balance_20261215/README.md)

## What to drive

Select **Benjamin 2027 | R20 No Aero** and **LHRe | Benjamin Dynamics Pad** in solo practice. In **Setup → DRIVER**, use the settings in the order Pedals / BobSim correlation / Mirror right R20.

- **0 / 1 / 0** reproduces the shipped comparison setup.
- **0 / 0 / 0** removes all four corrections above and keeps the custom physics. Use it as the comparison for mechanical assumptions.
- **1 / 1 / 0** limits accelerator request to 65% with a rate limit and brake authority to 34% for familiarization.
- **0 / 1 / 1** reflects the right-side tire convention. It reduces the straight-line pull in these tests. The correct physical mounting convention remains open.

The build includes an [original single-seater](../../Benjamin-AC-2027/assets/preview.jpg), [cockpit with slip indicators](../../Benjamin-AC-2027/docs/Cockpit.png), [synthesized rotor, stator, reduction and fan audio](../../Benjamin-AC-2027/docs/Benjamin-EV.wav) and a flat practice pad with 75 m markings, slaloms and two skidpad radii. Use it for line, steering and timing practice. Keep the absolute breakaway throttle, recovery behavior and steering effort provisional.

**Build verified on 15 December 2026.** All 48 installed car files and nine pad files matched the release. Offline replay rebuilt 140 files byte for byte from 100 recordings, including the [driver ZIP (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). The [reproduction guide](../../Benjamin-AC-2027/docs/Reproduction.md) explains the checks. No live game, new calibration or BobSim edit was needed for this summary.
