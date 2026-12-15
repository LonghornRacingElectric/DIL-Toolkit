> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Test method and interpretation

## What ran

The reference is Benjamin’s frozen 2027 vehicle definition (`../../BobDyn/BobSim/2027.yml`, external input) evaluated through BobSim’s reduced 14-DOF model (`../../BobDyn/BobSim/_0_Utils/dyn_py/models.py`, external input) and the [coupled benchmark used to build the DIL](../../Benjamin-AC-2027/tools/reference.py). It resolves six body motions, four unsprung vertical motions and four wheel rotations. It adds a rigid driveline, reflected motor and differential inertia, the BobLib clutch law, motor response, road-relative inclination and R20 forces with aligning moment. Dynamic runs include longitudinal and lateral tire relaxation. This study uses that specific benchmark. Full Modelica, driveline flexibility and physical testing remain outside its scope.

The other side is **Assetto Corsa 64-bit with CSP 0.2.11.0**. An isolated offline session ran the DIL on a level test pad at 100% track grip, 20 °C road and 20 °C air. A temporary copy had a separate car ID, track ID, names for the two graphics files, a controller for repeatable inputs and a 3 ms logger. The harness verifies the game, CSP, installed car, pad, release sources, test script and vehicle files by hash. See the [recording manifest (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and the [release calibration log](../../Benjamin-AC-2027/docs/Calibration.md).

The baseline uses the direct pedal map, BobSim correlation on and right-tire reflection off. The AC script replaces the native planar tire solution with R20 equations and has its own wheel, slip and driveline integration. The original calibration includes a bounded 9.5 ms steering lead, inertia corrections, and projection forces at the body and hubs. These are active unless a control explicitly turns them off. The inputs in this study specify the driver's handwheel before those internal corrections. The instrumented copy cannot test how a human perceives force feedback, sound, rendering latency or a catch at the wheel.

Both configurations use 257.640 kg including the driver, 46% front static weight, 1.5494 m wheelbase, 1.2700 / 1.2192 m tracks, Fv43 / Rv60 hardpoints, medium front bar, disconnected rear bar, a single rear motor with 3.31 reduction, and 84% front brake torque. No aero, regeneration, ABS or traction control. The physical car and real tires may differ.

## Maneuver design

The test families draw on [SAE J266’s steady directional response measures](https://saemobilus.sae.org/standards/j266_202504-steady-state-directional-control-test-procedures-passenger-cars-light-trucks), [ISO 4138’s steady circular tests](https://cdn.standards.iteh.ai/samples/54143/ef384390ed224b94b859e70f83a3cba2/ISO-4138-2012.pdf#page=8) and [ISO 7401’s transient steering tests](https://cdn.standards.iteh.ai/samples/54144/0ac5e593024f4cfab57c2b09aa5295d1/ISO-7401-2011.pdf#page=8). The amplitudes, windows, driver inputs and diagnostic thresholds are specific to this small formula car. The study makes no claim of standards compliance.

### Constant-speed steering

1. Solve 418 BobSim equilibria with fixed speed and signed handwheel at 1° spacing. Continue from the previous converged solution in each direction. The unknowns include body slip, yaw rate, axle torque, heave, roll, pitch, four unsprung positions and four wheel speeds. Require the largest scaled acceleration residual below 10⁻⁶. The equilibrium tire inputs are kinematic. The time-domain cases retain relaxed slip.
2. Test AC at 24 handwheel magnitudes per speed and direction on the same angle grid at 10, 16 and 22 m/s. Reset before each group of three angles. The speed controller remains connected during these holds. The handwheel ramps over 0.96 s. Each station lasts 2.98 s at 10 and 16 m/s or 2.72 s at 22 m/s. Average the final 0.68 s, which provides 226 or 227 physics frames. The controller’s pedal demand can differ from the steady BobSim torque. Compare [the 144 matched pairs](results/steady.csv).
3. Compute signed steady acceleration as `V r / g₀` and radius as `V / |r|`. Here `V` is speed, `r` is yaw rate and `g₀ = 9.80665 m/s²`. Compare the largest turn-directed value on the shared grid. Verify that the denser BobSim sweep leads to the same peak. Report the sampled band within 0.5% of each peak. It describes the plateau, without assigning a statistical confidence interval.
4. Test a subset in reverse station order and compare the tail-window means. Small ripple is greatest at high handwheel past the peak. The steady table retains the variation and change from using only the last 0.34 s.

For turn sign `s` equal to +1 left or −1 right, define excess steer in degrees as

```text
E = s [ H / 4.22694 − (180/π) (1.5494 r / V) ]
K = ΔE / Δ|aᵧ / g₀|
```

`H` is signed handwheel angle. The center steering ratio gives an equivalent road-wheel gradient in degrees per g. A positive gradient on the rising branch means understeer. A falling lateral acceleration with additional lock beyond the peak means the car runs wider. Do not classify that part of the curve from the sign of a secant across the peak.

The comparison uses piecewise-linear interpolation on the rising branch of each **matched grid**. [Equal-g intervals](results/gradients.csv) compare a fixed cornering demand. [Equal fractions of peak](results/relative_gradients.csv) compare the approach to the limit of each model, with the denominator still measured in actual g. For example, 90–98% spans 0.08 times each model's own peak. The 90–98% interval was chosen after examining the curves to compare their upper rising branches while avoiding the nearly flat tip. The tables include narrower intervals and the 98–99% range so this choice is visible. Sensitivities use measured mean front heading minus mean rear heading, an arctangent reference and a monotone cubic interpolant.

### Constant-radius steering

Use 9.125 m and 20.000 m circles. Target 0.40, 0.60, 0.80, 0.90, 1.00, 1.10, 1.15 and 1.17 g in both directions, plus 1.20 and 1.22 g on the left. The higher targets are beyond the right-hand limit on the tighter circle. These are **independent held states**. They do not follow a continuous increasing-speed lap.

For each target, set `V = √(R g₀ |aᵧ / g₀|)`, constrain BobSim yaw rate to `s V / R` and solve for steering. Use three AC pilot measurements bracketing the target to estimate the required angle by a local quadratic in handwheel angle. Start a separate 4.2 s hold at that estimate. If acceleration error exceeds 0.00035 g or the local steering residual exceeds 0.025°, correct the command once and make a new hold. This changed one command on the 20 m left circle at 1.22 g. Every value in [the circle table](results/circles.csv) comes from an independent confirmation or its measured correction. The steering search is a driver input change. It leaves the physics parameters alone.

### Open-loop inputs

All cases start with rolling speed established separately in each simulator. The AC pre-roll controller disconnects at time zero. There is no steering correction, speed controller or path controller after that point. See the exact [study inputs](experiment.py) and [release input definitions](../../Benjamin-AC-2027/tools/scenes.py). Smooth ramps use `3u² − 2u³` between endpoints unless identified as linear. Pedal values are fractions of the direct command, not fractions of realized tire force.

| Run | Entry | Command or purpose |
|---|---:|---|
| `step` | 16 m/s | +12° in 0.16 s from 0.27 s. Rise from 10 to 90% of final yaw, referenced to the pre-input level. |
| `slalom` | 16 m/s | ±14° at 0.78 Hz. Least-squares fundamental over two full-amplitude periods starting at 0.96 s, with a constant and linear trend. |
| `chirp` | 14.5 m/s | ±9° sine sweep from 0.3 to about 2 Hz with smooth entry and exit. |
| `brake` | 22 m/s | 31% pedal over 0.26 s, starting at 0.20 s. Measure distance to 10 m/s by integrating speed. |
| `trail` | 16 m/s | 23.5% brake, turn to +18° while releasing the pedal. |
| `exit` | 12 m/s | +24° then unwind as throttle rises to 48%. |
| `chicane` | 13 m/s | −21° to +22° and back to center, adding power on exit. |
| `hairpin` | 13 m/s | Brake to 15%, turn to −43°, unwind and accelerate at 32%. |
| `rolling`, `coast` | 10, 24 m/s | Roll on to 60% or run at zero pedal. Coastdown omits aero and regen and is unsuitable for real road-load estimation. |
| `ramp` | 16 m/s | Linear 0 to ±48° in 5.40 s plus a hold, on a common open-loop maintenance pedal. |
| `dwell` | 16 m/s | One ±20° cycle at 0.70 Hz with 0.50 s at the opposite peak. |
| `release` | 16 m/s | Turn to 16°, increase to 25.6% pedal and lift to zero over 0.12 s. |
| `corner`, `brk…` | 16 m/s | Hold ±18° on 4.8% pedal or release it and add 6, 9, 12, 22 or 32% brake. |
| `edge…` | 16 m/s | Hold ±28° near peak grip. From 2.70 s hold, lift, brush at 5% brake, brake at 15%, or increase to 26% throttle. |
| `drive…` | 16 m/s | Hold ±18°. From 1.92 s ramp from 4.8% to the stated target over 0.36 s. Observe 1.56 s from the start of the ramp. |
| `long…` | 16 m/s | Same entry and pedal as the named pickup, with up to 4.02 s of observation. |
| `pulse…` | 16 m/s | Same turn, 36% left or 32% right. Lift over 0.12 s after the stated delay and hold the wheel. |

The eight cases listed first reuse the existing release input definitions and were run afresh. They measure repeatability against known calibration cases. The new experiments in steering saturation, brake and throttle pickup test different conditions. Results are deterministic simulator comparisons, with no statistical inference to a real vehicle.

## How the timed comparison works

- The rolling speed target is common. AC resets before each trial and accelerates into the entry state. BobSim starts from its independent straight-running equilibrium with zero initial motor torque. Suspension, wheel, tire and driveline states can differ slightly at entry.
- BobSim stores samples every 6 ms. AC records every 3 ms. The paired files use every other AC frame from command onset without fitting a time delay. The last common tick is at or before the nominal duration. [Synchronization checks](results/synchronization.csv) cover clock, frame, steering, gas, brake and entry-speed agreement. Individual event times use each simulator’s full native output clock.
- In transient runs the body acceleration is the inertial velocity derivative resolved on body axes. AC reconstructs world velocity and uses a centered 3 ms difference, with one-sided endpoints. BobSim evaluates the derivative and angular cross product. AC's logged yaw is angular velocity projected onto vertical. BobSim uses heading rate. These differ slightly with roll and pitch. Positive is left. Steady comparisons use speed times yaw rate.
- RMS is the square root of mean squared AC minus BobSim error in native units. Wheel metrics pool all four corners. Signed bias, mean absolute, 95th-percentile absolute and maximum absolute errors are separate. Compare [all channels](results/errors_by_channel.csv) and [coverage](results/tire_domain.csv). Do not average unlike maneuvers into a single similarity score.
- Every trajectory starts at the origin pointing along positive X. Y is left. AC position minus BobSim position is projected along BobSim’s heading and left axis at each instant. This compares positions at equal time. It is sensitive to both velocity and heading differences.
- The paired window ends just before either simulation leaves the longitudinal or lateral slip range, reaches 8° absolute body slip or runs out of common records. The exported CSV retains a `scored` flag so excluded samples remain inspectable. The relevant low-load and inclination excursions stay visible. Event detection follows each simulation separately up to the same cutoffs. A missing crossing before a cutoff is unknown. Only a completed observation can count as a non-crossing in a bracket.
- The displayed high-slip tail is qualitative. Beyond the slip bounds the DIL blends toward a sliding-force direction, whereas the reference continues the fitted function. At extreme yaw the body-slip display uses a forward-speed floor. No prediction of post-spin motion or driver recovery follows from it.

## What qualifies as oversteer here

The steady gradient and transient markers answer different questions. A positive steering gradient and a front axle with very little additional lateral force identify steady understeer. A constant-steer pickup can still provoke power oversteer as combined slip, differential torque and load transfer change the yaw balance.

**Slide warning.** Use the first crossing of `−s β = 5°` after pedal pickup, with linear interpolation of consecutive samples. Check the direction of motion and compare yaw against the 4.8% hold. This is a chosen finite-window marker. It can occur while the front still runs more slip angle than the rear. Conversely, rapid rotation can precede 5°. The [sensitivity table](results/thresholds.csv) reports 3°, 5° and 7°, with counts of censored tests. Pedal brackets show sampled inputs. A longer application, different entry speed, steering angle, differential, tire or pedal map can move them.

**Rear-led rotation.** In each constant-steering segment, require all of the following for at least 42 ms. Report the beginning of the qualifying interval and retain the state 42 ms later.

1. Outward body slip is at least 2° and greater than it was 60 ms earlier.
2. Turn-directed, load-weighted rear slip angle exceeds the corresponding front slip angle. Front and rear averages weight their two tires separately.
3. Turn-directed yaw rate exceeds the small-angle kinematic rate `V δ / L`. Here `δ` is the mean front heading minus mean rear heading, in radians, and `L` is wheelbase.

This conservative indicator looks for growing sideslip, rear slip dominance and high yaw at fixed steering. During a transient the velocity-heading rate also includes sideslip rate. The indicator cannot prove dynamic instability or assign a unique physical breakaway point. The [rotation table](results/rotation.csv) includes tests with equal left/right tire weights, nominal steering ratio and a 3% yaw plus 0.10° slip-angle margin. The [power-lift table](results/power_lift.csv) changes only the timing of throttle release while holding steering fixed.

**Turn-in yaw impulse from the tires.** [The paired rotation table](results/rotation_pairs.csv) gives AC delay only when both models pass the same rule. [The tire moment table](results/yaw_moments.csv) compares forces on the same nominal geometry. For each held pickup with a valid BobSim marker, integrate from pedal onset to that marker and to its confirmation 42 ms later. Only use times supported by both records. Trapezoidal integration uses each native clock. Multiply by the turn sign so positive moments turn the car further into the corner.

Project each tire onto body axes using the logged wheel heading δ. The common lever arms in meters are x = +0.836676 front and −0.712724 rear, and y = ±0.635 front and ±0.6096 rear. The plus sign on y denotes the left wheel.

```text
X = Fx cos δ − Fy sin δ
Y = Fy cos δ + Fx sin δ
Mz,tire = Σ (x Y − y X + Mz)
```

For each axle, `lateral` is x times the sum of Y. `split` is half the track times right X minus left X. The latter includes wheel heading. `rear_split_tread` isolates the Fx cos δ contribution. The difference row is AC minus BobSim. The two runs can have close motor torque while individual longitudinal contact forces differ through wheel acceleration, slip and differential action. These contributions interact as the states diverge. The nominal calculation omits contact point migration, 3D frame differences, AC correction forces, hub inertia and body coupling. It is a diagnostic for the measured tire forces, not a complete angular momentum balance or a causal decomposition.

**Corner braking.** Call a wheel effectively locked if its absolute circumferential speed at unloaded radius stays below 5% of vehicle speed for at least 42 ms. This uses angular speed, independently of the tire force fit. The [action table](results/actions.csv) preserves observations across the commanded window, including any high-slip tail, so that lock can be identified. The scored force comparison still stops at the first slip cutoff.

## Tire and force-path checks

The local 12 psi R20 file (`../../BobDyn/BobSim/_0_Utils/tire_templates/Round9_Hoosier_43075_R20_16x7p5_10_7in_12psi_MF52_Hybrid.tir`, external input) combines the 43075 16×7.5-10 lateral and aligning behavior with 43100 18×6-10 longitudinal and combined-slip donor data on a 7-inch rim. The road scale of 0.6225437131 applies once to PDX1, PDX2, PDY1 and PDY2. This is a common assumption in both models. The comparison tests simulator agreement and cannot establish physical accuracy of the donor, scaling or load extrapolation.

| Input | Fit interval | Treatment in this study |
|---|---:|---|
| Normal load | 197–1,207 N | Below 197 N the evaluator uses the lower-bound coefficients and scales the result by supported load. Flag out-of-domain loads. |
| Signed inclination | 0 to +4° | Use negative logged road-relative camber, with the source signed convention. Flag excursions separately. |
| Tire slip angle | ±12.25° | End scoring before the first excursion. |
| Longitudinal slip | −0.35 to +0.25 | End scoring before the first excursion. |

At every steering station, [replay the MF5.2 forces](capacity.py) with the measured normal loads, slip angles, longitudinal slip, wheel headings and inclination. For each axle, translate both slip angles together in the turn direction within the allowed angles on a 501-position grid including a separate current-state sample. Preserve the angle split and project `Fy cos δ + Fx sin δ` onto the body lateral axis at each wheel. Divide current force by the maximum axle sum in the sweep. Reserve is the extra force available at the same or greater slip angle. Use ±0.05° for a local derivative. This is a frozen-state force diagnostic. It does not solve a new cornering equilibrium. Independent per-tire peaks could otherwise overstate axle capacity.

The [power-state replay](results/power_states_reserve.csv) uses the closest paired 6 ms samples. [Snapshots](results/snapshots.csv) interpolate at an exact marker time. Dynamic AC load, integrated tire state and logged force are sampled at different phases of a physics tick. The replay residual and the no-longitudinal-slip and load-swap columns are diagnostics. They do not substitute for the force telemetry.

**Signed tire check.** The baseline uses the same signed MF function at all wheels. A separate diagnostic reflects the right tires’ slip angle and inclination before evaluation, then reflects lateral force and aligning moment back. This changes the treatment of residual offsets and combined slip. The resulting change in left/right behavior shows sensitivity to the convention. It cannot establish which convention matches the installed real tires.

**Vertical balance check.** In the reduced model, the suspension and geometric link forces on the sprung body have equal and opposite reactions at the unsprung masses. At steady equilibrium, the summed normal load follows

```text
Σ Fz = m_unsprung g + m_sprung [ g cos(roll) cos(pitch) + (ω × v)_body,z ]
```

Body-axis lateral acceleration has a vertical projection when the car rolls. As a result, the logged normal load sum in this reference can fall below static weight on a flat turn. [The identity check](results/dense_bob.csv) uses every solved steady state. AC’s original correlation mode compensates part of the frame difference, including a pitch-related normal term. It does not apply the corresponding lateral normal term.

The [projection diagnostic](projection.py) cancels only the contribution of body-y tire force to world vertical acceleration through an additional body-z acceleration. No reference coefficient, installed file or baseline trajectory was changed. This intervention changes subsequent states, including load transfer. The resulting peaks overshoot AC, and power sensitivity changes. It is evidence for one mechanism. It does not isolate every cause of the discrepancy or establish which force convention matches hardware.
