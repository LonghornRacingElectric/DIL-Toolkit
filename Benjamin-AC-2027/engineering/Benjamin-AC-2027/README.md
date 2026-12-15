> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 | R20 No Aero

**Installed in Assetto Corsa for solo practice.** The car uses the 2027 BobSim Fv43 / Rv60 suspension, a medium front bar, no rear bar, the 12 psi R20 hybrid, one rear motor and no aero. The benchmark is the 2027 model with the full R20 equations, driveline and transient slip. Physical car correlation is still open.

[Interactive comparison (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Calibration log](docs/Calibration.md) · [Motor preview](docs/Benjamin-EV.wav) · [Reproduction](docs/Reproduction.md) · [Driver ZIP (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip)

![Benjamin at the starting line on the Dynamics Pad](assets/preview.jpg)

## Drive it

1. In Content Manager, select **Drive → Practice**. Search for **Benjamin 2027 | R20 No Aero** under **LHRe**. Choose **27 | Ember & ivory** and **LHRe | Benjamin Dynamics Pad**. Start a dry session with no opponents.
2. Keep Custom Shaders Patch and extended physics enabled. This build uses [CSP car physics scripts](https://github.com/ac-custom-shaders-patch/acc-extension-config/wiki/Cars-%E2%80%93-Physics-Scripts) and was tested on CSP **0.2.11.0** in 64-bit AC. The R20, motor, dash and sound require CSP.
3. Use manual shifting with paddles or a gear-up binding. Enter the cockpit with the wheel visible. From **N**, shift up once to **D**. There is one forward ratio and no clutch operation. At rest, two downshifts from D select **R** through N.
4. For the first few runs, open **Setup → DRIVER** and set **Pedals** to **1**. Practice limits accelerator request to 65%, ramps it in and gives the brake 34% of direct authority. Allow extra stopping distance.
5. For comparisons, return **Pedals** to **0**. Roll into 40–55% throttle over about half a second. Start braking around 15–25% pedal. The direct map has no ABS, traction control or regen. Even a sudden half-pedal launch can cause wheelspin.

Use the normal calibrated steering profile. Verify that the virtual wheel follows the physical wheel one to one around center and reaches ±120° at lock. For comparable runs, use 100% surface grip, 20 °C road and air, and zero wind. Disable assists, fuel burn, damage and tire wear. Hardware torque and VR eye position have not been calibrated.

### Pick the setup for the job

| Use | Pedals | BobSim correlation | Mirror right R20 |
|---|---:|---:|---:|
| First drive or keyboard | 1 | 1 | 0 |
| Benchmark and direct pedals, shipped default | 0 | 1 | 0 |
| Try less straight-line pull | 0 | 1 | 1 |
| Disable steering lead, artificial frame forces and inertia corrections | 0 | 0 | 0 |

The signed R20 fit produces lateral force even under straight acceleration. A small steering correction matters. With the wheel centered, the default 65% ramp carried the car outside the lane before 75 m. Mirroring reflects the right tires' signed response. The data do not establish which mounting convention best matches the physical car. All three switches retain the R20 equations.

![Cockpit showing speed, gear, RPM, slip indicators, pedals and the 25 m marker](docs/Cockpit.png)

The upper strip shows motor speed. The lower bars show brake and accelerator input. The four squares above **km/h** map to FL, FR, RL and RR in plan view. **Red** warns of [braking slip below −35%](docs/Front-lock.png), **orange** of [drive slip above +25%](docs/Rear-spin.png), and **yellow** of slip angle beyond ±12.25°. These are tire-fit bounds. The squares do not check load or inclination and do not indicate optimum slip. The dash shows PRACTICE for the reduced pedals, RAW when correlation is off and PAIR for mirrored right tires.

### Try the pad

- The straight is 4 m wide, with boards every 25 m and a checkered line 75 m from the pit origin in each direction. The 75 m results use position telemetry from rest. There is no automated event timer.
- The slalom lines are 13 m to either side, with 15 m cone spacing. The first cone is 30 m from center. Use the slalom on the left as you leave the pits.
- Turn left or right from the start to find 9.125 m and 25 m circles. Their centers are 34 m and 97 m from the origin. The cones and paint are visual guides. The flat pad has one pit box and no AI racing line.

## How close it is

| Exercise | Assetto Corsa | 2027 BobSim with R20 and driveline |
|---|---:|---:|
| Guided 75 m, 65% initial ramp | 4.496 s | 4.496 s |
| Guided 75 m, 70% initial ramp | 4.308 s | 4.308 s |
| Guided 0–100 km/h, 65% initial ramp | 3.617 s | 3.615 s |
| Largest correction to 75 m, 65% ramp | 0.664° | 0.686° |
| Largest guided offset to 75 m, 65% ramp | 9.31 cm | 9.63 cm |
| Zero-steer lateral position at 75 m, 65% ramp | 3.36 m right | 3.55 m right |
| First +25% rear-slip crossing, 0.30 s ramp | 72.5–73.0% pedal | 72.0–72.5% pedal |
| 350 N heave pulse, peak displacement from rest | 4.109 mm | 4.082 mm |
| 170 N·m roll pulse, peak angle change | 0.214° | 0.215° |
| 240 N·m pitch pulse, peak angle change | 0.279° | 0.279° |

The timed ramps blend to full accelerator after launch. The guided runs use the same steering controller in each test rig. It is absent from the driver car. Differences smaller than an AC physics step of 3 ms are below the useful timing resolution. These results apply to repeatable simulated inputs. The [timestep check](inputs/refinement/summary.csv) showed that a 1 ms integration underestimated the centered launch drift. The launch benchmark uses 0.5 ms. The 0.25 ms and 0.125 ms checks gave the same 65% offset to four decimal places.

- **R20 at the same wheel state.** In 56,383 [recorded wheel samples](results/scores/contact.json) at or above 3 m/s and within the declared fit bounds, AC differed from the independent tire calculation by 0.070 N longitudinally and 0.018 N laterally RMS. For 4,156 samples beyond the load or slip limits at those speeds, the errors rose to 63 N and 111 N. Each comparison uses the same measured load and slip, so it tests the tire calculation separately from the whole vehicle.
- At **20 held turns** between 0.37 and 1.04 g, mean absolute errors were 0.0025 g in lateral acceleration, 0.0034° in roll, 0.0148° in sideslip and 9.95 N per wheel in vertical load.
- At **31 prescribed-radius targets**, the 22 cases inside the load bounds averaged 0.0025 g error. The nine with extrapolated loads averaged 0.0084 g. A converged point does not establish maximum grip.
- Slalom yaw-rate RMS error was **0.169°/s** at 0.78 Hz. Three additional sequences gave 0.146°/s for a slower slalom, 0.207°/s for a steering frequency sweep and 0.445°/s for a brake-to-power reversal. The reversal briefly pushed the inside front beyond the fitted braking slip interval.
- **Reference choice matters.** Against the same R20 in the simpler 14-DOF equations with equal rear torque and no aligning moment, the default car differed by 0.0882 g over the same turns. Removing those effects from the AC test rig as well gave 0.0066 g. The delivered car includes both to represent the specified LSD and steering response.

Use this for dry steering practice, direction changes, moderate braking and corner exit. The present model cannot establish the real 16-inch traction limit, spin recovery, endurance performance or steering effort. The 16-inch R20 fit uses an 18-inch R20 donor for drive, braking and combined slip. At 73.5% throttle over 0.30 s the simulations diverge sharply after breakaway.

## What ships

The [ZIP (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) contains only the car and pad under `content/`. The [file manifest (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and [ZIP hash (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) identify the build. Source, test controllers and recorded data remain outside the game. No Python app is required.

- The car is in `content/cars/lhre_benjamin27_r20` and the pad is in `content/tracks/lhre_benjamin27_lab`.
- Verify the installation with `python install.py --check`. On another PC, install the ZIP into the AC root with CSP enabled. The installer refuses to replace a differing car or track.
- If the DRIVER settings or dash are missing, check CSP, extended physics and steering wheel visibility. For sound, keep Engine and Transmission channels audible. The car loads four original WAVs using CSP. A conventional car sound bank is intentionally absent.
- The [sound preview](docs/Benjamin-EV.wav) uses recorded AC motor speed, torque and pedal demand. It is a normalized dry mix. AC adds spatial effects. The [rear view](docs/Rear.jpg) and cockpit images are in-game captures of the original model.

See the [calibration log](docs/Calibration.md) for individual tuning decisions and [reproduction guide](docs/Reproduction.md) for the reference equations, commands and telemetry.
