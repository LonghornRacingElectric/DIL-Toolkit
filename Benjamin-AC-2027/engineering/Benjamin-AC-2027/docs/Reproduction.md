> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Reproduce the Benjamin 2027 comparison

[Driving guide](../README.md) · [Offline trace viewer (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Calibration log](Calibration.md) · [Result integrity](../results/verification.json)

The driver package contains the original car and pad. Keep this project for the model inputs, analysis and evidence. The default target is a **no-aero 2027 BobSim reduced vehicle with R20 forces and aligning moment, rigid driveline, limited-slip differential and tire relaxation**. All measured comparisons are between simulations. The 2027 effective spring and bar input lacks the attachments needed for a full physical Modelica suspension.

## Rebuild or check without starting AC

Run commands from `Benjamin-AC-2027`. This build used Windows x64, Python 3.12.10, Bahnschrift and Segoe UI. The [requirements](../requirements.txt) describe the engineering environment. No Python installation is needed to drive. For a clean environment in PowerShell, use the following commands.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py checks/replay.py
```

[Replay](../checks/replay.py) works in a new temporary folder with empty game and profile paths. It builds the car and pad from the frozen inputs. It regenerates the telemetry tables from 100 binary recordings, then recalculates the scores, sound preview and report. It compares SHA-256 hashes with the archived files and exits with an error on a mismatch. It never starts AC. Windows fonts, library versions, line endings and compression versions can affect byte identity. Retain unmodified files for this check and keep Python assertions enabled.

The inputs include the original skin preview, two driver checks, reference trajectories and the development trial summary. Offline replay cannot reproduce a live AC session, recreate those photographs or rerun the earlier tuning trials. It checks what follows from the saved measurements.

| Independent command | Purpose |
|---|---|
| `python build.py` | Regenerate `out/assettocorsa`, the ZIP, manifest, checksums and wave statistics. This only writes the project. |
| `python install.py --check` | Compare all installed payload files to the local ZIP and tree. Override the default root with `--game "D:\path\to\assettocorsa"` if needed. |
| `python checks/tires.py` | Compile the delivered scripts and compare the function extracted directly from the release against the Python tire evaluator in both LuaJIT 2.1 and Lua 5.1. |
| `python checks/construction.py final` | Check 46 values in the generated files, read the KN5 and sound headers, reconstruct component inertia and compare static loads. |
| `python tools/score.py final` | Compare the archived raw and mirrored variants and the default. Evaluate all 19 ordinary and stress histories against the relaxed reference, with additional direct and refined comparisons where available. |
| `python checks/release.py` | Verify the archive, source-to-script assembly, instrumented script hashes, saved settings, data integrity, force delivery and viewer samples. Refresh `results/verification.json`. |
| `python checks/report_test.py` | Optional HTML regression in locally installed Chrome. Set `BB_TMP` to a writable temporary directory for screenshots. No network resources are required by the report. |

The separate `Benjamin-2027-Engineering.zip` includes the project, measurements and the small game ZIP. Extract the engineering archive to a working folder. Its `Engineering-files.sha256` lists the included hashes. To rebuild the archive in this project run `python tools/archive.py`. To check it in place use `python tools/archive.py --check`. Only the smaller ZIP goes in AC.

The optional [AC installer (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) only adds missing car and track folders after verification. It refuses an existing payload with different bytes. The [AC ZIP (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) contains no scripts for test control or data collection.

## Define the target

1. [Source identity](../inputs/source.json) pins the BobSim Docker image, `2027.yml`, the R20 file, the Python evaluator and the transient tire source. [Vehicle inputs](../inputs/vehicle.json) include digests of the actual kinematic and dynamic sources, controller records, motor, differential, brake templates and road convention.
2. The input is `2027 Fv43 Rv60`, version 0.2.0, with front medium ARB, rear disconnected, 54% rear weight and effective wheel rates. BobSim supplies the hardpoints, nonlinear rack motion, masses, body equations, suspension, normal loads and initial state. Set `cl_area_m2` and `cd_area_m2` to zero. Use R20 radius and vertical stiffness on all four wheels.
3. Use `Round9_Hoosier_43075_R20_16x7p5_10_7in_12psi_MF52_Hybrid.tir` with `MF52Tire` from the Round 9 analysis. Multiply only PDX1, PDX2, PDY1 and PDY2 by 0.6225437130779028 once. [Export](../tools/targets.py) checks the full [road coefficient set](../inputs/road_parameters.json). Do not apply the factor a second time to the track.
4. The source hybrid uses 16-inch 43075 cornering and moment tests with an 18-inch 43100 donor for drive, braking and combined slip. Its strongest direct cornering evidence covers approximately 222–1,112 N with 0°, 2° and 4° inclination. Retain the full fitted coefficients. Avoid inferring measured coverage from a model evaluation.
5. [Reference](../tools/reference.py) extends `VehicleModel14DOF` with the selected MF5.2 evaluator. It uses the solved linkage on a 33 × 33 front jounce and rack grid, ±55 mm jounce, ±31 mm rack, and a one-dimensional rear curve. The [180 linkage samples](../inputs/linkage.csv) are independent geometric checks of the source. The [assembly check](../results/scores/construction.csv) separately verifies the 16 transformed pickup locations in AC.
6. Both motor and differential use the 2027 parameters and BobLib defaults. The model adds reflected motor/input rotor inertia to the common rear rotation and shaft inertia to each side. It uses the BobLib friction law for lock torque, model loss curve, 2 ms torque response and wheel braking. It sums tire Mz about road normal. Front and rear antiroll contributions, sprung inertia and unsprung vertical dynamics remain in the reduced model.

In the diagnostic **forces-only** equilibrium, the wheel torques split evenly and Mz is absent. In **instantaneous slip**, the same coupled vehicle uses kinematic slip without deformation states. These answer different questions. The [calibration log](Calibration.md) compares the resulting errors and documents all three reversible setup controls.

## Regenerate the reference in Docker

This step is optional. The [wrapper](../BobSim.ps1) uses an already available image by its immutable ID. These custom export, inverse-equilibrium and input-history jobs have no BobSim Make target. Each call runs one study script in the pinned container with network disabled. BobSim and the evaluator mount read-only. The study folder is writable. Run in a separate copy to keep the frozen comparison intact. The workspace must contain `BobDyn\BobSim` and `analysis_outputs\bobsim_round9_20261129`.

```powershell
# Save the list before regenerating any results.
$cases = foreach ($csv in Get-ChildItem -LiteralPath .\inputs\maneuvers -Filter "*.csv") {
    if ($csv.BaseName -match '^lane_') { continue }
    if ($csv.BaseName -match '^(accel|launch|slalom|step)_transient_fine$') { "$($Matches[1]):fine" }
    elseif ($csv.BaseName -match '^(.+)_direct$') { "$($Matches[1]):direct" }
    elseif ($csv.BaseName -match '^(.+)_transient$') { $Matches[1] }
}
if ($cases.Count -ne 51) { throw "Expected 32 standard, 15 direct and four refined histories" }
.\BobSim.ps1 -Study targets
.\BobSim.ps1 -Study turns
.\BobSim.ps1 -Study scenarios
.\BobSim.ps1 -Study compliance
.\BobSim.ps1 -Study maneuvers -Run $cases
.\BobSim.ps1 -Study lane
.\BobSim.ps1 -Study refinement
.\BobSim.ps1 -Study rest
```

For a shorter check use `.\BobSim.ps1 -Study maneuvers -Run @('accel','slalom','step:direct','accel:fine')`. An explicit `-Workspace` can point to a separate checkout with the same source hashes. The vehicle reference scripts consume no measurements or code from the game. Separately, `.\BobSim.ps1 -Study contact_targets` evaluates the Round 9 function at measured AC wheel states for the contact test below. It reads the archived AC data. Use a copy of this study with the original recordings or run it after recording a new set.

## What each test measures

### Tire forces and wheel speed

The [R20 source](../src/r20.lua) works in SI units. Tire coordinates point forward, left and up. Positive κ drives. The input inclination follows the left-pointing spin axis, with the opposite sign to the recorded BobSim camber field. The [vehicle script](../src/vehicle.lua) projects wheel velocity onto the road to obtain Vx and Vy. It obtains suspension travel, load, pose and road normal from AC. For relaxation lengths σx and σy and deflections u and v, the continuous model is

```text
Veff = sqrt(Vx² + 0.25)
du/dt = Rω − Vx − Veff u/σx       κ = u/σx
dv/dt =    − Vy − Veff v/σy       α = atan(v/σy)
```

The lengths depend on load and inclination. AC advances longitudinal deflection and spin 24 times per 3 ms. It advances lateral deflection once with the exact constant-speed decay and evaluates the average of the old and new deflections. Wheel forces come from the combined-slip function, including shifts and the fitted aligning moment. AC still solves the vertical contacts. It applies force offsets in its own axis order and a hub torque to replace the native aligning moment. The [calibration log](Calibration.md) describes the low-speed terms, extrapolation and other differences.

- [Component checks](../results/kernel_check.json) use 6,072 grid states, 16,384 in-range Sobol states, 4,096 negative-inclination states and 360 edge combinations per runtime. This checks Fx, Fy, Mx, My and Mz against the supplied function. Chassis loading uses Fx, Fy and Mz. Numerical agreement does not increase the coverage of the original measurements.
- [Delivery checks](../results/scores/delivery.csv) compare the requested pair at tick i with the next exposed AC wheel force at i+1. All 108,368 pairs in the 21 default-suite histories, including the extended run and practice map check, agreed at the logged precision. This checks how AC receives the demands. In-game wheel loads, slip states, steering torque and reference histories are separate checks.
- The separate [recorded-state check](../checks/contact.py) starts with [independent Python predictions](../inputs/contact_sources.json). Read inclination from the spin axis on the level pad. Compare the force reported by AC on the following tick and the requested Mz on the current tick against a single independent calculation at the mean slip. The mean of the 24 forces need not equal the force at the mean slip. Results retain all ticks, grouped first by wheel-center speed below 3 m/s, then by load or slip outside the declared interval, then by inclination outside the interval. The remaining group includes 56,383 in-range records. These time samples come from the same vehicle. They cannot establish repeatability across independent tests. See [group errors](../results/scores/contact.json), [per-run results](../results/scores/contact.csv) and [worst samples](../results/scores/contact_worst.csv). The largest longitudinal discrepancy inside the bounds was 13.64 N at the left front in the brake-to-drive reversal.
- The [rack check](../checks/rack.py) reconstructs kingpin axes and rack gain at measured wheel poses. Project the patch force moment and Mz onto each axis, then apply virtual work through the tie rods. The native steering signal and the calculated torque have Pearson correlation 0.99949 across 21 [plateaus (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip), including straight ahead. Both use AC's contact data. This checks sign and shape. It cannot set the gain in N·m at the driver's hands.

### Steering, acceleration and braking

[Inputs](../tools/scenes.py) are common to the two solvers. The [reference integrator](../tools/maneuvers.py) initially used RK4 at 1 ms from rest with tire deflections. For rolling starts or instantaneous slip it uses BDF with relative tolerance 10⁻⁵ and maximum step 15 ms. The refined calculation uses a 41 × 41 grid with 0.5 ms RK4 or BDF at relative tolerance 5 × 10⁻⁷ and maximum step 6 ms. The [time histories](../inputs/maneuvers/) report 6 ms intervals.

**Use the 0.5 ms results for all 20 standing-start cases.** The [convergence test](../tools/refinement.py) varied time step separately from rack resolution. With zero handwheel and the 65% ramp, 41 grid points gave 2.7198 m of right displacement at 1 ms and 3.5455 m at 0.5, 0.25 and 0.125 ms. Changing from 33 to 49 grid points at 0.25 ms left the offset unchanged to four decimals. The 0.5 and 0.25 ms results also agreed on which side of the +25% slip boundary the 71.5, 72, 72.5 and 73% ramp cases fell. See the [19-case table](../inputs/refinement/summary.csv).

[Rest runs](../tools/rest.py) regenerate all 20 standing starts. For those cases `bob(name)` uses `*_transient_fine.csv`. The original 1 ms runs remain available with `bob(name, "original")`. Rolling starts use the default BDF reference. In the step and slalom checks, refining the rolling-start solver changed reference yaw rate by less than 0.00003°/s RMS. [Earlier reference comparisons](../results/scores/default_original.csv) preserve the original scores for context. This change to numerical resolution did not change any AC physics.

The [AC test](../checks/dynamic.py) resets before each run. It checks wheel speeds at rest and uses a speed controller for the rolling entry only. From t = 0 the pedals and handwheel follow the same open-loop schedule as BobSim. For the default tests, initial speed must be within 0.05 m/s and inputs within 0.0002 of their reference values in pedal fractions or handwheel degrees. The yaw response, slip and other states are free to diverge. The [scorer](../tools/score.py) compares every second AC frame with a reference sample. It applies no shift, smoothing or phase adjustment. The optional lag estimate is diagnostic only. RMS sideslip error excludes speeds below 3 m/s.

**Guided launch** adds a single control loop only in the laboratory. Each simulator steers from its own speed, lateral displacement Y and heading ψ. The [reference pilot](../tools/lane.py) and the [AC pilot](../checks/guidance.lua) share the same rule. Use L = max(4 m, 0.42 s × speed). The handwheel target in radians is −2 × 1.5494 × 4.22694 × (Y/L + sin ψ) / L, limited to ±15° and filtered with a 65 ms time constant. No trajectory passes between solvers. The controller is absent from the release. The lane reference checks its unsteered path against the original 65% run.

- 65% run — reach 65% in 0.42 s. Blend to full pedal from 3.38 to 4.14 s.
- 70% run — reach 70% in 0.34 s. Blend to full pedal from 3.10 to 3.92 s.
- Time to 75 m uses the first crossing of the plane normal to the initial heading. Time to 100 km/h uses speed magnitude. Both use linear interpolation. Neither accounts for human reaction or roll-out. Differences below one AC step are unresolved.
- [Ramp sweep (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) — ramp from zero to a constant 69–78% demand in 0.30 s. Report either rear κ above +0.25 through 1.38 s. This is a fit-boundary test. Do not equate it to the slip at peak force.

### Held turns and body response

[Trim](../tools/reference.py) solves 14 scaled generalized acceleration residuals at a specified speed, with either fixed handwheel or fixed yaw rate. It also solves the sustaining torque. For 9.125 m and 25 m, [continue](../tools/scenarios.py) in both directions until the solution fails or the load falls below 5 N. The failed rows remain in [circles.csv](../inputs/circles.csv). The reported cases have maximum scaled residual below 10⁻⁶. AC then holds the reference **speed and handwheel**, with no control of yaw rate or radius. The [steady recorder](../checks/holds.py) averages the final 680 ms of each plateau. Lateral acceleration here is V × yaw rate divided by 9.80665. The load flag requires every wheel in both models to lie in 197–1,207 N. It does not enforce the separate inclination and slip limits.

For the [stationary test](../tools/compliance.py), BobSim restrains horizontal movement and omits planar tire force. Both rigs apply a 350 N downward pulse, 170 N·m roll pulse and 240 N·m pitch pulse, each a squared sine. Peak changes use the initial settled reading of each simulator. BobSim settled with 0.02698° pitch and about 587.16 / 676.14 N on each front / rear tire. AC sat at about 581.13 / 682.21 N. The [raw comparison (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) preserves initial values as well as changes. The small pulse errors do not erase this static offset.

## Reading the evidence

| Folder | Contents |
|---|---|
| [final (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 80 recordings. 13 standard maneuvers, three additional sequences, three extreme-slip tests, two extra runs for sound and practice, 13 throttle ramps, a chassis pulse test, seven sets of held angles, 31 prescribed-radius targets and seven sets with corrections disabled. |
| [final_raw (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | Six steering and launch recordings with the correlation switch off. |
| [final_mirror (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | Five runs with reflected right-side tires. |
| [additional (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | Two lane-following recordings and seven sets of held angles with equal drive split and zero aligning moment. |
| [scores](../results/scores/) | Direct comparisons in engineering units, including [all viewable moving tests](../results/scores/summary.csv), [per-wheel contact checks](../results/scores/contact.csv) and [steady errors](../results/scores/steady.json). |

Each `manifest.json` identifies the engine, patch, car physics, separate measurement wrapper, loaded data files and sources. Each `.npz` stores `x` as a float32 matrix at one row per AC physics tick. There are 40 shared channels plus 30 channels for each wheel, in FL, FR, RL, RR order. Use `pre` to skip approach frames for open-loop tests. [Capture](../checks/capture.lua) declares the raw column offsets. [Drive](../checks/drive.py) and [dynamic](../checks/dynamic.py) implement the coordinate conversion. The converted CSVs use meters, seconds, N, N·m, positive steering and yaw to the left, signed angles in degrees for columns ending in `_deg`, radians otherwise, and dimensionless slip. The estimated AC yaw channel is angular velocity about world up. The reference reports the time derivative of Euler yaw. They agree closely at small roll and pitch.

For team telemetry integration, the driver script already exposes controller inputs through CSP. Read these in the car physics state as `scriptControllerInputs`. They are specific to this car and build. No included logger runs in normal practice.

| Zero-based channel | Meaning |
|---|---|
| 3i, 3i+1, 3i+2 for i = 0…3 | Wheel slip angle in radians, longitudinal slip ratio, requested Mz in N·m |
| 12…15 | Predicted end-of-step wheel speed in rad/s |
| 16, 17 | Motor RPM and signed motor-shaft torque in N·m before final drive |
| 18, 19, 20, 21 | Practice map, normalized steering before lead (left negative), correlation mode, reflected-right mode |
| 22…25 | Last sampled surface grip for each loaded tire, limited to 0…1 |
| 29, 30, 31 | CG projection magnitude in N, signed sum of hub-normal terms in N, inertia correction magnitude in N·m |

## Repeat live measurements only in a separate test installation

For normal use, follow the [driving guide](../README.md). The following is a lab procedure. It creates a temporary AC test session with an input controller and modifies the lab's AC profile. Run it from a duplicate project in a dedicated Windows test profile with the AC release car, pad and `BenjaminBench27` app absent. The helper checks for collisions and refuses to stage over installed content. Keep backups of that profile. The simulator can also update replay, odometer, camera, crash and recent-session history.

1. Use a 64-bit AC installation with CSP 0.2.11.0, Steam available and extended physics enabled. Close the simulator and launcher. Keep the test offline in solo practice. Use an empty `results/runs` directory in the duplicate project. The runner resumes existing recordings and rejects a different manifest.
2. Set `BB_AC` to the lab game folder and `BB_TMP` to a fresh local directory. If the test account redirects Documents, set `BB_DOC` to its actual `Assetto Corsa` user folder. This variable only tells the test script where to read and restore files. The game itself uses the active Windows account. Build the project before starting the procedure.
3. Start an instrumented session, run the suite and restore the staged lab files. The example uses PowerShell 7.4 or newer for native command error handling. Keep a separate empty scratch path for each independent series. If a test stops after starting a session, use `python checks/session.py restore` in the same environment.

```powershell
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$env:BB_AC = "D:\AC-Lab\assettocorsa"
$env:BB_TMP = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid()))).FullName
python build.py
try {
    python checks/session.py start
    python checks/suite.py final
} finally {
    if (Test-Path -LiteralPath (Join-Path $env:BB_TMP "running.json")) {
        python checks/session.py restore
    }
}
```

4. In the same isolated environment, test the driver scripts without appending the physics recorder. The separate CSP app supplies the controls. The last command inside the block restarts the car with a dedicated measurement wrapper for the two additional comparisons.

```powershell
try {
    python checks/session.py start --driver
    python checks/driver.py
    python checks/extra.py start lane ablation score
} finally {
    if (Test-Path -LiteralPath (Join-Path $env:BB_TMP "running.json")) {
        python checks/session.py restore
    }
}
```

5. To repeat the Magione check, set `BB_TRACK` to `magione` and `BB_HIDE_STEER` to `1` in a separate lab shell. Repeat step 4 through `python checks/driver.py` and its restoration block. Omit `checks/extra.py`. This check is a brief pit drive.
6. For a new dataset, run `.\BobSim.ps1 -Study contact_targets` after capture, then `python checks/tires.py`, `python checks/contact.py`, `python checks/construction.py final`, `python tools/score.py final`, `python tools/listen.py` and `python tools/report.py`. Use `checks/release.py` and `checks/replay.py` to check the original release. Those checks include archived sample counts and expected release values. Evaluate new data on their own merits and keep the original release for comparison.

The [pad check](../results/driver_check.json) tested neutral, drive, braking, halt, reverse, steering, the three setup controls, full practice pedal and return to defaults. The [circuit check](../results/circuit_check.json) exercised another track. Physical wheel output was disabled and the test session was muted. All four sound events reported valid and running. The [dry preview](Benjamin-EV.wav) uses [synthesized waveforms](../tools/audio.py) with the [measured straight-line run (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). Headphone and speaker levels, hardware torque, wheel-driver filters, VR and endurance behavior remain unverified.

## Implementation sources

The [CSP physics interface](https://github.com/ac-custom-shaders-patch/acc-extension-config/wiki/Cars-%E2%80%93-Physics-Scripts) and [Lua SDK](https://github.com/ac-custom-shaders-patch/acc-lua-sdk) describe the car-side extension mechanism. The test manifest pins the local binaries used. The mesh writer follows the [KN5 structure](https://github.com/gro-ove/actools/blob/master/AcTools/Kn5File/Kn5Writer.cs). [Geometry](../tools/model.py), [driver](../tools/pilot.py), [pad](../tools/pad.py), [display](../src/dashboard.lua) and motor sounds were built for this project. No other simulator is a performance target.
