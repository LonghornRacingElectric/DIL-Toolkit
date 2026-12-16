# 2027 in Assetto Corsa · v1.1.0

[Driver ZIP](../../downloads/Benjamin-AC-2027-v1.1.0.zip) · [Setup on a second rig](../../downloads/Install-Benjamin-AC-2027-v1.1.0.md) · [Handling data](handling.csv) · [Wheel and road-load data](wheel-summary.csv)

**Try Correlation OFF first.** Use the default **Pedals 0** and **Mirror right R20 1** in both cars. Look for **PAIR** on the dash. The new feedback includes the front R20 aligning moments. The extra travel at the start of the accelerator makes a small adjustment easier. At the same motor torque the rear can still break away.

![Turn release, sideslip, force feedback and coastdown for 2027](comparison.png)

## What the driver reported

The driver reported no force feedback on a separate wheel rig. The driver described continuing rotation after steering release, especially with power and Correlation ON. The original build had no aerodynamic load or rolling resistance. Testing also exposed a wheel-input launch problem on this PC. Only the software path has been tested here. Use the operator's normal low-force procedure to confirm direction, strength and feel on the physical rig.

## Corner exit and recovery

Tests used the original 64-bit Assetto Corsa, CSP 0.2.11 build 3465, the level 2027 Dynamics Pad, full surface grip, dry weather, no wind, 26 °C air and 37 °C road. Each run started from the pits. A temporary physics-rate driver brought the car up to speed and set the handwheel. It regulated speed through turn-in, then ramped pedal travel over 0.36 s and held the wheel angle. At 1.56 s after pickup it lifted over 0.12 s and returned the wheel to center over 0.22 s. It applied no countersteer. The test recorded another 1.5 s after the start of the release. Two additional tests per mode returned the wheel while holding 36% pedal. They started the return after 1.0 s.

The following figures use 16.3 m/s entry speed and ±18° at the handwheel. Each cell shows the larger peak across both directions **before the wheel started to return**. The earlier car used the direct accelerator, original signed offsets and no road load. It had the same low-speed wheel wake fix for testing. The local v1.0.2 and public v1.0.1 physics scripts differ in the crawl-speed slip guard and startup check.

| Pedal | Earlier ON | Earlier OFF | v1.1.0 ON | v1.1.0 OFF |
|---|---:|---:|---:|---:|
| 32% | 18.69° | 7.14° | 0.71° | 0.70° |
| 36% | 71.34° | 35.76° | 1.04° | 1.02° |
| 40% | — | — | 1.65° | 1.60° |
| 45% | — | — | 7.33° | 6.12° |
| 50% | — | — | 50.84° | 44.65° |

- At 32% in the difficult direction, the earlier ON car was still rotating at about 142°/s half a second after the wheel reached center. Both new cars were below 0.01°/s at that point. With a lift and no added power, the earlier cars also settled. Returning the wheel can stop the rotation without returning the car to its original heading.
- When the driver **kept 36% pedal** and straightened the wheel, peak sideslip including the recovery stayed under 0.82° across the new cars. Tests at 10 m/s and ±40° with 36% pedal and at 22 m/s and ±10° with 40% pedal stayed below 2.3°. These are specific cases.
- At 45%, ON peaked at 9.86° including recovery. OFF reached 7.13°. In the more sensitive direction, ON took longer to settle. At 50%, both modes spun in both directions. The tire slip exceeded the calibrated range. Treat the spin as a warning. Its precise trajectory has little predictive value.
- **Equal pedal travel does not mean equal torque.** At 32% pedal the earlier peak motor torque was 67.45 N·m. The revised map produced 33.87 N·m. At 50% the revised car produced about 68.5 N·m and spun. This change makes the pedal easier to meter. It supplies no extra grip. Choose **Pedals 2** to test direct requests.

The scripts ran at 3 ms steps in a test copy with a command and measurement harness appended to the packaged script. The two shipped scripts are byte-identical apart from the fixed correlation flag. No driver, test branch or shared memory logger ships in either car. The [56-run table](handling.csv) contains 16 earlier and 40 new runs. [Selected traces](handling-traces.csv) retain one row per eight ticks. Sideslip is the signed angle from forward to lateral body velocity. The table reports magnitudes for peaks. The negative and positive runs use opposite handwheel signs. Where the car spins, the angle can wrap at ±180°. Compare onset and yaw rate before that point.

## What changed relative to the physical car and BobSim

| Item | v1.1.0 choice and reason |
|---|---|
| Steering | Apply the front R20 aligning moment through AC's hub force interface. Keep AC's own rack, driver gain and effects. Car multiplier 3 → 6. This is a simulator output calibration. Physical steering torque has not been measured. |
| Right tires | Mirror the right tire slip and inclination entering the fit. Reflect lateral force and aligning moment on return. Default 1. The tire coefficients and road multiplier remain unchanged. Actual tire mounting and conicity need physical confirmation. |
| Brakes | Direct and road settings now use a 337.5 N·m per-side combined torque budget, previously 750 N·m. The 84% front fraction stays fixed. Practice remains 255 N·m. Brake pedal feel and travel need rig calibration. |
| Accelerator | Pedals 0 requests 0.30p + 0.70p². Pedals 1 retains the 65% cap and launch ramp. Pedals 2 is linear. The motor, differential, 3.31 reduction, tire forces, mass, CG, nominal inertia and suspension parameters retain their 2027 inputs. |
| Speed | Taper positive drive torque to zero at 33.528 m/s, with 275 N·m per m/s of remaining speed. The 6,500 rpm shaft guard stays in place. This is a driver-training limit. There is no speed clamp, braking or regen to hold the car back on a descent. |
| Road load | Both cars use the same effective rolling coefficient and wingless body drag described below. The visible wings remain cosmetic. |
| Correlation | Both cars retain AC contact loads and wheel-center yaw inertia. ON still adds the 2027 inertia cross terms and a 9.5 ms steering lead capped at 3°. OFF leaves both to AC. No artificial yaw damping, countersteering, traction control or grip boost was added. |
| Launch | Wake AC's stationary physics for a live, unlocked torque request in D or R below 5 km/h. Hold brake authority. Without this, AC reported roughly 98 N·m at 52% pedal on the virtual wheel and stayed below 0.08 km/h. |

The previous ON mode applied a force at the CG, changed normal forces and canceled 60% of nominal wheel-center yaw inertia (18.35 kg·m²). These were attempts to match the reduced BobSim formulation. A controlled trial at 45% pedal with the new road load, mirroring and pedal curve gave 56.58° peak sideslip including release with both earlier corrections. With both removed, it gave 9.86°. Peak motor torque was 57.91 N·m in both runs. The comparison isolates the combined effect of these corrections. The original [correlation plots](../../correlation/README.md) predate these changes. No new BobSim runs or physical-car validation are claimed.

## Steering force

AC still calculates suspension reactions and the native tire's aligning moment, even with the custom planar forces active. A direct hub torque corrected the yaw response in the older version. It did not carry that correction into the steering signal. With the same load and steering input, removing the R20 aligning torque from the old yaw calculation made little difference to the wheel packets.

The new front path applies **R20 Mz minus native Mz** through equal and opposite forces at ±0.18 m from each wheel center. Their net force is zero. Their moment about the road normal equals the correction. AC's steering-aware hub interface receives the pair once, with no drive reaction. The rear hubs continue to use the direct torque correction. The car never writes a raw wheel force, spring or damping signal.

During equal ±64° handwheel sweeps the only test change was the steering multiplier on those two forces, 0 or 1. Both used FFMULT 6. [Virtual work at the steering linkage](../../engineering/Benjamin-AC-2027/checks/rack.py) converts tire forces, aligning moments and measured suspension geometry into rack-equivalent handwheel torque. One scale factor per trace fits the normalized AC output to that torque. The [3 ms traces](rack-traces.csv) and [fit results](rack-summary.csv) cover the moving portion above 39 km/h and 1° handwheel magnitude.

| Same gain and chassis | Peak AC output | RMS error vs scaled R20 reconstruction | Correlation |
|---|---:|---:|---:|
| Native feedback only | 20.4% | 3.14% of full scale | 0.9780 |
| R20 moment routed to the rack | 50.2% | 0.67% of full scale | 0.99996 |

The projection uses model inputs and simulator measurements. It checks implementation consistency. The fitted gain cannot establish the torque in a real driver's hands.

### DirectInput and driving

The [wheel summary](wheel-summary.csv) and [sampled traces](wheel-traces.csv) use the wheel input path in AC. A vJoy virtual device supplied the steering axis, pedals and gear buttons. A temporary observer recorded live telemetry. The pre-update car needed the stationary wake fix to launch on this profile. Tests captured signed constant-force commands at the virtual device using the [vJoy SDK](https://github.com/shauleiz/vJoy/blob/master/SDK/inc/vjoyinterface.h). The [96,785 force commands](force-packets.csv) retain the signed 16-bit value from bytes 2 and 3 of report 5, effect 1. Divide by 10,000 for the normalized request. Elapsed time uses the capture clock from the first telemetry sample in each run. The `in_phase` column selects commands in the named interval. Peak values use every command within that interval. The slower telemetry traces interpolate the device samples and can miss brief peaks. The setup used no physical wheelbase.

| Slalom at about 58 km/h, ±19.2°, 1.6 s period | Game gain | Peak command |
|---|---:|---:|
| Earlier ON | 100% | 9.67% |
| v1.1.0 ON | 100% | 48.59% |
| v1.1.0 OFF | 100% | 48.45% |
| v1.1.0 ON | 50% | 24.29% |

The feedback changed sign with steering, eased as front slip grew in the wider sweep, and followed global gain. No sampled constant-force packet reached saturation. The vJoy log also reported failed effect/property calls. The constant-force stream itself was observed. Wheel firmware, mounting, direction at the rim, driver-side filters, VR and actual rig settings remain unverified.

## Road load and braking

The effective rolling loss is 0.0245 × normal load at each contact, converted to a resisting moment at the relevant spin radius. It fades below 0.35 m/s of tread speed, drops to zero for an unloaded tire and reverses with wheel rotation. The front wheel predictor and native resisting torque agree. The rear calculation includes the moment before solving the coupled axle and differential. Native tire drag is zero to avoid a second charge. The combined rolling force was about 61.9 N on level ground.

AC supplies drag through one body element at the origin with a 1 m² reference area and a constant effective CdA of 0.60 m². The lift lookup and lift gain are both zero. The AC physics API reported CdA 0.60 m² and ClA 0 m². The earlier chassis correction forces are absent. The shell has cosmetic wings.

| Straight coast, about 7.2 s | Speed at start → end |
|---|---:|
| Earlier car | 92.16 → 92.16 km/h |
| Rolling only | 91.77 → 86.09 km/h |
| Body only | 90.78 → 74.16 km/h |
| v1.1.0 ON | 92.24 → 70.39 km/h |
| v1.1.0 OFF | 92.23 → 70.38 km/h |

The reported phases start 0.6 s after lifting with motor torque and both pedals at zero. Initial speeds vary slightly. The isolated runs are development builds with only one road-load term active. Both installed cars reached 74.78 mph on the flat pad. There was some open-loop heading drift at full power. Both passed the 75 m point within 0.1 m of center and the 200 m point about 2.6–2.8 m off center without any steering correction.

At 20% pedal near 70 km/h the earlier car averaged 0.54 g deceleration. The new car averaged 0.30 g including road load. With 65% pedal the new car averaged 0.80 g in the braking window. These values use measured longitudinal acceleration after the first 0.35 s of each brake application. They are separate from the 45% torque setting.

### Confidence in the coefficients

The team’s Orion coastdown force budget is a proxy for 2027. The original team plot separates a blue drivetrain band, an orange vehicle band and a red wing increment. Only the orange band informs this calibration. The unreviewed team note *Coastdown drag budget over nominal CG endurance trace* estimated approximately 62.7 + 0.370v² N with v in m/s. Measuring that band again gives [62.1 + 0.371v² N](orion-body-plot.csv). Its axes use 825 pixels between 8 and 20 m/s and 405 pixels between 0 and 600 N. At 261.07 kg and 1.225 kg/m³ these figures support an effective coefficient near 0.024 and a body CdA near 0.60 m². They do not isolate the R20 tire's rolling moment. Bearings, alignment, drivetrain subtraction and road conditions can affect the result. Extrapolation above the plot's 20 m/s upper speed is unvalidated.

A separate check used [105 coast and 15 lifted-wheel windows](orion-windows.csv) from eight straight sections of `orion_1780282644709_coatdown_no_aero.csv` and three sections of `orion_1780284096347_spindown.csv`. Speed came from motor RPM, 3.31 reduction and 0.2045 m radius. Each 0.85 s linear slope used at least 70 samples. Selection used accelerator travel below 0.025, front brake signal below 20, absolute requested and reported torques below 1 and 1.5 N·m, and comparable spin and road speeds. Straight runs needed ≥7 s duration and a 99th percentile absolute steering angle ≤10°. The spindown fit used a quadratic in speed. Road force fits used a common quadratic slope and one constant per run with robust soft-L1 loss.

The resulting bare-car CdA moves from 0.77 to 0.49 m² as the assumed wheel-side spindown inertia moves from 0.20 to 0.80 kg·m². Those are sensitivity cases. The raw traces cannot uniquely separate tire drag from other losses. A measured 2027 coastdown and known rotating inertia should replace these estimates.

## Audit and reproduction

Use the [installer and test instructions](../../BUILD.md). Run `python verify.py` in this folder to recheck the saved tables. Run `python plot.py` with Matplotlib to regenerate the figure. The [correction trials](correction-tests.csv) hold pedal calibration, tire mounting and road loads fixed within each comparison. Compare matched speed, steering and gas rows. A single maneuver run is deterministic evidence for this build and setup. It does not provide a confidence interval for other tracks, drivers or tire conditions.

Compared with public v1.0.1, this release also includes the earlier low-speed slip fix and motor sound decay after brake and throttle overlap. It adds a read-only wheel configuration check and an optional, reversible car-slot swap for diagnosis. Both entries retain the same R20 coefficients, driveline, suspension and single-speed gearing. Historical correlation and videos used a different setup. Prefer the current driver package for a live comparison.
