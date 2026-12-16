> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](../../../downloads/Install-Benjamin-AC-2027-v1.1.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# 2027 • Calibration and departures from the car

> [The v1.1.0 change record](../../../validation/v1.1.0/README.md) supersedes the historical defaults and steering, road load, pedal and correlation settings described below.

This is the change record for the dry, no-aero R20 driver simulator. It separates **choices made to match BobSim**, **AC implementation details** and **unknowns in the actual car**. The [viewer (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip), [measured comparisons](../results/scores/) and [reproduction notes](Reproduction.md) give the evidence. All test results use a flat surface unless indicated.

The earlier comparisons used DRIVER values 0 / 1 / 0 for ON and 0 / 0 / 0 for OFF. The current ZIP provides separate entries and defaults to mirrored tires in both. The table below records the old ON corrections. Both modes still use the same AC suspension, R20 equations, motor model and differential. Neither mode has been correlated against a physical car.

## What I adjusted to get closer

| Setting or code | Change from the mechanical starting point | Why I kept it | Risk to real-car fidelity |
|---|---|---|---|
| `steer()` | Added 9.5 ms of lead to the normalized handwheel input. Filter time constant 12 ms, rate limit 4.5 full-scale units/s, maximum correction ±3° at the handwheel. | Reduces dynamic lag through the AC steering path. Leaves the steady ratio and 87.9 mm/rev rack gain intact. | Makes transitions arrive earlier. Wheel drivers, latency compensation or steering filters can add another timing change. |
| `tensor()`, off-diagonal entries | Added the reduced-model inertia cross terms of +0.293, −5.299 and −0.049 kg·m² in xy, xz, yz order. AC uses a diagonal box for the sprung body. | Restores roll/yaw coupling. Adding products alone cut slalom roll RMS error from 0.01394° to 0.00748° in the development sweep. | A torque computed from the previous 3 ms of motion approximates an inertia tensor. It changes phase and can saturate. |
| `tensor()`, yaw | **Cancels 60% of the wheel-center contribution to yaw inertia**, equivalent to 18.35 kg·m² at the nominal pose. AC still carries all four hub masses. The angular correction is −ΔI·α − ω×(ΔI·ω), capped at 120 N·m and inactive below 1 km/h. | BobSim's reduced yaw equation uses sprung inertia. The AC wheel centers also contribute to yaw. Full cancellation was less consistent in fast steering. | **Largest deliberate inertial departure.** The car can rotate more readily than the complete mass assembly would suggest. This correction is not a recommendation to reduce the real car's inertia. |
| `frameCorrection()`, tangential | Applies a force at the combined CG along the projection of body up onto the road. Magnitude is bounded by 0.04 times vehicle weight, about 101 N. | Matches the reduced equations' body-frame force resolution on a level road. | Artificial force changes the apparent cornering balance and longitudinal acceleration. It can add or remove energy. Banked, rough and off-camber roads are unverified. |
| `frameCorrection()`, normal | Applies the sprung fraction of the pitch-related projection of longitudinal tire force along the ground normal at each loaded hub. Limits each input to ±45 N before weighting. No lateral normal term. | Reduced the load error in acceleration and braking. Across 21 time histories the largest absolute summed correction was 42.5 N, during front lock. | Artificial vertical reaction changes loads under power and braking. Both frame terms fade below 6 km/h and at low support loads. They require three contacts and near-aligned body and road normals. There is no aerodynamic term. |

For A/B evidence, see the [default runs](../results/scores/default_transient.csv), [corrections off](../results/scores/raw_transient.csv) and [steady comparisons](../results/scores/steady.json). The default model never reads reference trajectories or test names while driving.

### What the correlation switch changed

These comparisons keep the signed tires, direct pedals and coupled BobSim reference. Each column gives the **error relative to the reference**. The switch changes all three corrections together. Single-factor trials are listed below.

| Quantity | Correlation off | Correlation on |
|---|---:|---:|
| 0.78 Hz slalom, yaw rate RMS | 1.577°/s | 0.169°/s |
| 0.78 Hz slalom, wheel load RMS | 17.34 N | 8.73 N |
| Hairpin, sideslip RMS | 0.0821° | 0.0175° |
| 65% launch ramp, speed RMS | 0.316 m/s | 0.015 m/s |
| 20 held turns, mean absolute roll error | 0.0175° | 0.0034° |
| 20 held turns, mean absolute sideslip error | 0.0394° | 0.0148° |
| 20 held turns, mean absolute lateral force error per wheel | 9.93 N | 2.93 N |
| 20 held turns, mean absolute vertical load error per wheel | **8.84 N** | 9.95 N |
| 20 held turns, mean absolute lateral acceleration error | **0.00213 g** | 0.00248 g |

I prioritized steering response, body motion and tire force over the last two small increases. To evaluate the physical assumptions, run the same maneuver both ways. Switching correlation off retains the AC driveline compensation and the tire behavior outside the fit.

### Numerical check before judging a launch

I changed the reference solver after checking convergence. This did not change the driver package. With the steering centered, the 65% run moved 2.72 m right with the initial 1 ms step. It moved 3.55 m right at 0.5, 0.25 and 0.125 ms. Varying the suspension grid across 33, 41 and 49 points had negligible effect at 0.25 ms. The 0.5 and 0.25 ms sweeps both put the first +25% rear slip crossing between 72.0% and 72.5% demand. AC stayed inside the slip interval at 72.5% and crossed at 73.0%. At 73.5%, AC crossed after 0.814 s and BobSim after 0.580 s. Their yaw rates had opposite signs by 1.38 s. See the [convergence sweep](../inputs/refinement/summary.csv) and [slip sweep (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip).

The final standing-start comparisons use 0.5 ms integration and a 41 × 41 lookup. [Earlier errors](../results/scores/default_original.csv) and the initial 1 ms traces remain available for comparison. The historical calibration trial table keeps its original reference.

### Alternatives tested and rejected

The [development table](../results/scores/calibration_trials.csv) has 77 rows from eight variants. One brake attempt followed a spin and missed the starting speed. It is marked invalid and excluded. Final open-loop runs each reset the car before accelerating to the entry condition. These trials describe changes in this simulator and do not measure hardware.

- A full wheel-center yaw subtraction with 9 ms of lead gave 0.0202° RMS sideslip error in the slalom, versus 0.00583° with the partial correction and 9.5 ms. The full version helped hairpin yaw slightly. Both variables changed in that trial.
- Resolving lateral **and** longitudinal force along the hub normals improved hairpin wheel-load RMS error from 14.03 N to 6.39 N. It also raised roll error from 0.00684° to 0.02163° and sideslip error from 0.0175° to 0.0280°. I retained only the longitudinal term.
- A static 18.75 N·m pitch couple shifted axle loads toward BobSim's settled state. Hairpin yaw-rate RMS error rose from 0.00385 to 0.00970 rad/s. I kept the nominal mass distribution.
- Moving the lateral normal reaction to the CG with the static couple increased hairpin sideslip RMS error to 0.0802°. I removed both.
- An additive aligning moment left a native residual in the yaw balance. The final model subtracts the previous native aligning moment at the same hub before applying the R20 moment. It does not inject a separate force-feedback signal.

## Optional driver aids in the setup menu

| DRIVER option | Default | Alternative | Interpretation |
|---|---|---|---|
| Pedals | 0, direct | 1, practice | Limits accelerator request to 65% and its rise to 1.55/s. Brake torque is 34% of the direct map at the same pedal position. No wheel-slip controller. This changes pedal authority and can extend braking distance. |
| BobSim correlation | 1, on | 0, off | Disables steering lead, both frame-force corrections and the tensor correction together. Select this for a sensitivity test. The R20 model stays active. |
| Mirror right R20 | 0, same signed tire at each corner | 1, reflected | On the right, flip inclination and slip angle before evaluation and flip lateral force and aligning moment after it. This changes conicity, camber response and signed combined-slip offsets. The actual tire mounting convention and conicity need confirmation. |

The signed model has a steering pull. A zero-handwheel 65% ramp crossed the 75 m plane **3.36 m right in AC and 3.55 m right in BobSim**. This run is a longitudinal timing comparison and would leave a four-meter lane. The [mirrored runs](../results/scores/mirror_transient.csv) show the trade. Mirroring reduced the offset to 0.52 m right but raised the yaw-rate RMS error in the same run from 0.099°/s to 1.901°/s. Keep the signed fit for comparisons. The [guided launches](../results/scores/lane.csv) used independent steering corrections to keep the cars in the lane.

## AC implementation choices that stay active in both modes

| Area | Source and implementation | What could differ on the real car |
|---|---|---|
| Mass and position | 257.640466 kg with driver, 46% front. 226.796185 kg sprung, 7.711070 kg per hub. AC takes a sprung front fraction of 0.45456. Subtract 0.075 kg in `TOTALMASS` for 0.1 L dummy fuel. Consumption disabled. | The loaded R20 centers and point masses give an estimated 291.04 mm combined height vs 292.10 mm nominal. The sprung height is 304.014 mm. Settle pitch and axle loading depend on the linkage. |
| Diagonal inertia | Equivalent box gives sprung roll/pitch/yaw of 14.044 / 74.410 / 74.267 kg·m². Before the corrective moment, a point-hub reconstruction gives 26.313 / 93.375 / 104.863 vs 26.796 / 94.180 / 105.609 kg·m² for the complete BobSim assembly. | The reconstruction omits hub shape inertia. Wheel spin uses the reduced model's 0.020 kg·m² per wheel. See [mass audit](../results/scores/mass.json). |
| Geometry | 1.5494 m wheelbase, 1.2700 / 1.2192 m tracks. Double wishbones front and rear. Transform the eight independent pickups at each end to the wheel frame. Mirror across the centerline. Rear tie rod fixed. Design toe and camber zero. | No elastic joints, steering compliance, chassis twist or CAD packaging. Steering travel ±120°, ratio 4.22694 near center. The actual wheel headings come from linkage motion. |
| Suspension | Effective wheel rates 16,377 / 23,162 N/m and symmetric damping 1,470 / 1,915 N·s/m. Convert the medium front bar of 11,949.8 N·m/rad with track squared. Rear bar off. Set spring preload from nominal sprung load. | Effective rates include squared motion ratios. No motion-ratio progression, damper dyno or rocker simulation. 125 kN/m bump stops and travel limits around 32–35 mm are guard values. |
| R20 | Four independent MF5.2 evaluations with load, inclination, slip angle and signed drive/braking slip. Scale PDX1, PDX2, PDY1 and PDY2 by **0.6225437130779028 once** as in the frozen road study. No extra fitted grip multipliers. Radius 200.822 mm, vertical rate 121,305 N/m, vertical damping 115.844 N·s/m. | 43075 16×7.5-10 on a 7-inch rim at fixed 12 psi. The 16-inch tests supply lateral and moment evidence. Drive/brake and combined slip borrow from the 18-inch 43100 R20. No thermal, wear, pressure-growth or wet model. |
| Contact coupling | AC solves road contact and vertical support. Replace native planar force using the CSP final offsets. Replace aligning moment at each hub. Compute Mx and My for verification but omit them from chassis loading, consistent with the chosen reference. Tire LUTs in `tyres.ini` support AC initialization. | Native slip gauges, tire temperatures and audio cues can differ from the MF states. Additional surface grip is limited to 0–1. No separate native rolling drag. Coastdown needs real data. |
| Slip and launch | Use BobLib transient deflections, 24 longitudinal/spin substeps per 3 ms tick and averaged lateral deflection. At 667 N and zero inclination the relaxation lengths are 196.35 / 310.82 mm. Use √(Vx² + 0.25) and fade lateral force and Mz below 1 m/s. | Launch, standstill and reversal are sensitive to this treatment. No contact memory when unloaded. A 0.30 s throttle ramp crosses +0.25 slip between 72.5% and 73.0% in AC and between 72.0% and 72.5% in the reference. These bounds are specific to that ramp. |
| Extreme slip | Bound angle and slip at ±1.2 rad and ±2. Outside the fit, blend the extrapolated MF force toward the sliding direction while retaining its magnitude. Fade Mz to zero by twice the fit boundary. Below 197 N scale the minimum-load curve toward zero. | Deliberate stability provision. At a 73.5% ramp, yaw diverges strongly after both rear tires break loose. Extrapolated spin direction and recovery are unsuitable for tuning. |
| Native driveline | Override combustion torque and clutch capacity, set native differential locking to zero and apply electric torque at both rears. Cancel measured native drag with 0.00997327 N·m/rpm. Account for an extra 0.04 kg·m² in AC's common axle mode. Compensate loaded-radius torque at the rear and during front braking. | Calibration depends on AC/CSP versions. Front free rolling uses loaded radius, while driven slip uses unloaded radius. No explicit compliant halfshaft oscillation. |
| Motor and LSD | 3.31 single reduction. 0.02521 kg·m² motor rotor, 0.04 input rotor and 0.02 per rigid halfshaft. 230 N·m request limit, 80 kW electrical cap, 96% motoring plus speed loss, 2 ms response, 219.6 N·m current-limited peak and 6,500 rpm cutoff. LSD preload 20 N·m, power/coast 0.35 / 0.15, kinetic ratio 0.85, transition 1 rad/s and viscous term 0.05 N·m·s/rad. | Short-run acceleration only. No SOC, voltage sag, inverter dynamics, thermal derate after 120 s, backlash or shaft torsion. Reverse is a convenience. No regenerative braking. |
| Brakes | Direct input gives 1,500 N·m total, 84% front. Each front can apply 630 N·m and each rear 120 N·m. Near zero speed the discrete brake step arrests a wheel without driving it backward. | Inherited bias and BobLib controller maximum. No pressure-to-force calibration, hydraulic delay, pedal effort, ABS, TC or stability control. Large inputs can lock the fronts. |
| Driver feel and appearance | Native steering response, `FFMULT=3`. Original articulated driver, body and instrument panel. Four synthesized motor-order, gear and cooling loops follow RPM and demand. | The gain is a starting value. No hardware torque, VR, acoustic recording or CAD correlation. Visibility, sound and mirror placement are approximate. |

### Which version of BobSim this matches

The main reference augments the 2027 reduced equations with the R20 tire, its transient slip states, the aligning moment and the specified motor and differential. The simpler force-only case applies equal torque at the rears and omits aligning moment. The same 20 steering targets give three different comparisons.

| AC configuration | BobSim configuration | Mean absolute lateral acceleration error |
|---|---|---:|
| Delivered | Coupled | 0.00248 g |
| Delivered | Equal rear torque, no aligning moment | 0.08818 g |
| Same simplifications applied in the test harness | Equal rear torque, no aligning moment | 0.00660 g |

The two BobSim variants themselves differ by 0.08588 g on average. Changing the reference matters more here than the correlation switch. The simplified test is a [sensitivity check](../results/scores/forces_only.csv). The delivered car always has the LSD and aligning moment.

### Evidence boundary

- [Vehicle source](../inputs/vehicle.json) explicitly lists inherited parameters, including mass allocation, inertia, alignment, rack travel, brakes and powertrain. The R20 replaces the inherited tire fit. Do not treat the inherited fields as measured 2027 hardware.
- Tire bounds are 197–1,207 N, ±12.25° slip angle, slip ratio −0.35 to +0.25 and inclination 0–4°. Half the wheel inclinations in the 20 held turns fall on the negative side of the file convention. Correctly evaluating a supplied polynomial outside this range does not validate the tire.
- There are no drag or downforce gains. The optional frame forces can still change measured normal load and acceleration. A top-speed run in this setup is limited by motor speed.
- Start physical correlation with a steering-center and tire mounting check, coastdown, instrumented straight braking, measured wheel torques and both skidpad directions. Compare wheel loads, yaw rate, steering torque and slip. Retain separate records of the driver aids and correction switch.
