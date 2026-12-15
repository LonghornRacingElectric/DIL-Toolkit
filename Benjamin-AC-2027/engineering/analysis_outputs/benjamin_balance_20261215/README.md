> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 · BobSim and Assetto Corsa limit handling

[Open the interactive comparison (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Paired telemetry (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Results](results) · [Signal guide](Channels.md) · [Methods](Methods.md) · [Reproduction](Reproduction.md)

The [telemetry archive (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) contains the companion data and source. Keep the separate HTML report beside this file after extraction.

**Both simulations understeer at the steady cornering limit. AC sustains slightly higher lateral acceleration and is more forgiving when the driver adds power with steering held.** The handling difference on corner exit is large enough to matter for driver training. Use the AC DIL for turn-in, timing and line practice. Keep the onset of power oversteer and the size of a corrective lift as open correlation questions.

The benchmark is the coupled 2027 **reduced 14-DOF BobSim** model with nonlinear steering, suspension, the R20 hybrid, motor and limited-slip differential. The comparison uses new measurements from 64-bit AC with CSP and the installed DIL’s default physics in a temporary instrumented copy. The direct pedal map is active, BobSim correlation is on and right-tire reflection is off. Both have zero aero. All commands are scripted. There was no driver in the loop for these tests, and the released physics were left unchanged.

## Where steering agrees

Across 144 matched steering stations at 10, 16 and 22 m/s, the AC peak was **0.017–0.021 g higher**. At every peak, the R20 replay put the front axle at 99.6–100% and the rear at 77–84% of their calculated lateral-force peaks with the other tire states fixed. Further lock increased radius. That is the steady understeer signature.

| Speed | Turn | BobSim peak | AC peak | Handwheel at peak, BobSim / AC |
|---:|---|---:|---:|---:|
| 10 m/s | Left | 1.237 g | 1.256 g | 61° / 62° |
| 10 m/s | Right | 1.188 g | 1.209 g | 56° / 56° |
| 16 m/s | Left | 1.271 g | 1.288 g | 36° / 37° |
| 16 m/s | Right | 1.207 g | 1.228 g | 31° / 32° |
| 22 m/s | Left | 1.303 g | 1.320 g | 27° / 27° |
| 22 m/s | Right | 1.224 g | 1.243 g | 23° / 24° |

The peak is broad. At 16 m/s left, BobSim stays within 0.5% of peak from 32° through 40° on the tested grid. AC does so from 33° through 40°. Treat those bands as more useful than a one-degree difference in the winning point. See [all peaks and bands](results/limits.csv).

**At the same acceleration**, AC generally needs less extra steering close to the limit. At 16 m/s from 1.10 to 1.17 g, BobSim versus AC requires 6.17 versus 5.54 equivalent road-wheel degrees per g left, and 8.38 versus 6.89 right. The separate 36-point radius study confirms this pattern. At 1.17 g on the 9.125 m circle the required handwheel angles were 46.61° versus 46.34° left and 48.26° versus 47.10° right. All confirmed radii were within 4.3 mm of target.

**At the same fraction of each model’s peak**, the curves have a similar shape. The 90–98% steering gradients agree within 3.2% across all six sweeps. At 16 m/s they are 12.48 versus 12.47°/g left and 9.40 versus 9.24°/g right. The 98–99% band alone can differ by about 11% because the top is so flat. See [absolute](results/gradients.csv), [relative](results/relative_comparison.csv) and [circle](results/circle_hand.csv) comparisons.

## Where the rear responds differently

The fixed-steer pickup tests start at 16 m/s. When the throttle ramp begins, the cars are at about 16.33 m/s and 1.05 g. The handwheel stays at 18° while the pedal increases from 4.8% to a target over 0.36 s. The observation window lasts 1.56 s from pickup. The 5° outward body-slip warning describes how much the car has slid. A stricter indicator requires growing sideslip, higher load-weighted rear than front slip angle and yaw above the kinematic reference, together for at least 42 ms. See [definitions and sensitivities](Methods.md#what-qualifies-as-oversteer-here).

| Fixed steering test | BobSim | Assetto Corsa |
|---|---:|---:|
| Left · bracket for 5° warning | 32.25–32.50% pedal | 37.25–37.50% |
| Right · bracket for 5° warning | 28.25–28.50% | 29.50–29.75% |
| Right · 32% pedal, start of rear-led rotation | 1.080 s | 1.242 s |
| Left · 36% pedal, start of rear-led rotation | 0.924 s | No marker in 1.56 s |
| Left · 36% pedal, lift after 0.90 s, peak outward slip | 6.30° | 2.69° |
| Same lift, outward slip at end | 1.15° | 1.20° |

At **0.966 s into the 36% left pickup**, BobSim had reached 53.6°/s yaw and 5.86° outward slip. AC was at 39.5°/s and 2.73°. Drive torque was almost identical at 250.9 and 251.3 N·m. AC carried 74 N more rear load and its inside rear ran at 9.8% longitudinal slip versus 21.7% in BobSim. BobSim’s rear tires had begun to run more slip angle than the fronts. AC’s front slip angle still exceeded its rear by 1.02°. See [the same-time measurements](results/at_bob_rotation.csv) and the [complete paired trace (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip).

**How consistent is the delay?** In all [six right turns with a marker in both models](results/rotation_pairs.csv), AC rotated later. The difference fell from 219 ms at 30.5% pedal to 93 ms at 35%. All three alternative detection rules preserved the order. The only left turn with markers in both models was the 45% case. Its AC marker disappeared with the stricter margin or with equal tire weighting. Use the paired traces instead of inferring a precise left-side oversteer threshold.

**What changed the yaw response?** From pedal pickup to the BobSim confirmation, the difference in longitudinal force between the rear wheels gave AC 23.6 N·m·s less yaw impulse into the 36% left turn and 27.5 N·m·s less into the 32% right turn. The contribution from rear lateral force offset part of that difference. Summed over all four tires, the AC shortfalls were 15.1 and 15.8 N·m·s respectively. The [force breakdown](results/yaw_moments.csv) uses nominal contact locations and excludes 3D coupling and correction forces. It identifies where tire forces differed. It cannot apportion the discrepancy to the differential alone.

These pedal intervals are specific to the trajectory, window, differential and pedal map. They are not physical thresholds. In the [longer tests](results/long_events.csv), a 26% right pickup eventually reached 5° in both cars, after 2.15 and 2.64 s. At 35% left, BobSim crossed in 0.99 s while AC stayed below 3.55° throughout 4.02 s. The [7° check](results/thresholds.csv) could not establish an AC left threshold before leaving the slip domain.

**Lift and braking.** At ±28° steering and about 1.2 g, a pure lift increased yaw by 4.6–5.2°/s. Neither car reached 1.4° outward slip. A 5% brake brush produced a similar small rotation. At 15% brake, the inside front effectively locked in both directions and both cars. In the milder 18° corner at 22% brake, the inside front locked after 0.210 s left and 0.228 s right in both models. Lock comes from wheel speed. High-slip tire forces after lock are outside the fitted domain. See [braking and lift](results/actions.csv) and [lifting during a slide](results/power_lift.csv).

## Standard open-loop telemetry

The study contains **99 paired input histories** and 60,380 matched 6 ms samples, of which 57,696 enter the pointwise comparisons. Driver inputs were applied on the same clock. AC entry-speed error was below 0.0005 m/s. There is no best-fit delay. The following eight cases are fresh runs of existing release maneuvers. Agreement here includes the benefit of prior calibration. These cases are not blind validation.

| Maneuver | Yaw RMS (°/s) | Lateral RMS (g) | Sideslip RMS (°) | Wheel-load RMS (N) |
|---|---:|---:|---:|---:|
| [Step steer (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.252 | 0.0062 | 0.0050 | 9.5 |
| [Slalom (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.169 | 0.0038 | 0.0058 | 8.7 |
| [Frequency sweep (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.207 | 0.0045 | 0.0037 | 6.9 |
| [Straight braking (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.067 | 0.0021 | 0.0028 | 6.7 |
| [Trail braking (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.128 | 0.0025 | 0.0106 | 8.6 |
| [Unwinding exit (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.150 | 0.0035 | 0.0061 | 9.0 |
| [Chicane (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.156 | 0.0029 | 0.0085 | 9.7 |
| [Hairpin (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) | 0.221 | 0.0042 | 0.0175 | 14.0 |

**New steering tests.** The [left (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and [right (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) sine-with-dwell runs had yaw RMS differences of 0.203 and 0.212°/s and lateral RMS differences of 0.0056 and 0.0055 g. The [left (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and [right (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) slow ramps through peak grip increased those errors to 0.315 and 0.478°/s and 0.0116 and 0.0140 g. After 7.32 s, the two models were 0.55 and 1.18 m apart respectively. These differences can build up with identical inputs even when the short-term traces look close.

Braking from 22 to 10 m/s took 26.25 m in BobSim and 26.27 m in AC from pedal onset. The step yaw rise took 96 versus 89 ms. Slalom yaw amplitudes were 30.50 versus 30.44°/s. The estimated slalom lag difference was about 1.3 ms, below the 6 ms sample spacing. During [the longer 30% left exit (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip), the final AC position was 3.22 m outside and 1.65 m behind in BobSim’s final heading frame. Neither model countersteered.

## What limits confidence

1. **Shared tire uncertainty.** The 43075 R20 supplies lateral and aligning behavior. The longitudinal and combined-slip model uses the 43100 donor. The inside front was below the 197 N fit minimum at every steady peak. At the 36% left comparison above, it was only 46 N in BobSim and 39 N in AC. Some signed inclination inputs also fall outside 0 to +4°. Agreement cannot validate the physical tire in those conditions.
2. **Direction matters in the model.** Reflecting the right-side tire inputs and outputs in a separate 16 m/s test reduced the left/right peak difference from 0.064 g to nearly zero in BobSim, and from 0.060 to 0.009 g in AC. Confirm the mounting convention before diagnosing a chassis asymmetry. The default was left unchanged.
3. **The force conventions differ.** At the left 16 m/s peak, normal loads summed to 2,453 N in BobSim and 2,526 N in AC. A [single-term diagnostic](results/projection_peaks.csv) cancelling lateral force support in BobSim’s heave equation raised its peak from 1.271 to 1.305 g, past AC’s 1.288 g. The mechanism matters but does not account for every discrepancy.
4. **Control sensitivity.** Disabling the existing AC correlation package raised slalom yaw RMS error from 0.169 to 1.577°/s. At 16 m/s, it also raised AC’s left and right peaks by a further 0.021–0.023 g. Changing the order of 18 matched AC steering stations moved acceleration by at most 0.0014 g. See the [diagnostic runs](results/control_inputs.csv) and [peak controls](results/control_peaks.csv).
5. **Repeatability.** Across [45 AC repeats](results/repeats.csv) the largest yaw RMS difference was 0.00020°/s. All 38 power-on repeats kept the same 5° warning result and [rotation classification](results/rotation_controls.csv). The three repeated positive rotation events started on the same 3 ms ticks. Across 28 [independent BobSim integration checks](results/integrator.csv), the largest yaw RMS difference was 0.000055°/s. The warning result was unchanged for all 18 qualifying power cases. These checks measure numerical repeatability on this system.

For physical validation, prioritize signed tire mounting and matched 16-inch combined-slip data, then measured normal loads and rear drive torque during fixed-steer power pickup. Global grip changes would also disturb the steady response that already matches closely.
