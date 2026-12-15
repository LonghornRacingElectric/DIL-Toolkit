> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 | Why AC rotates later on power

[Explore all 12 pickups (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Per-run torque checks](results/lock_effects.csv) · [Load swaps](results/individual.csv) · [Rotation timing](results/timing.csv) · [Method and reproduction](Methods.md)

**Rear normal load is the first thing to reconcile.** The differential contributes to the yaw difference, but the two locking functions agree at identical inputs. AC carries more rear load under power. Its inside rear spins up less, so the clutch shifts less torque to the outside rear as the car rotates. The extra forward force at the outside rear in BobSim adds yaw into the corner.

This is a comparison of the no-aero DIL with the **coupled reduced 14-DOF** BobSim benchmark. These are scripted simulator tests. The installed car and the benchmark are unchanged.

## What the differential test showed

The DIL disables AC's native differential locking. Its Lua controller computes the clutch torque from the speed difference between the halfshafts and the input torque after rotor acceleration. Both simulations use 20 N·m of preload, 0.35 drive and 0.15 coast locking fractions, a 1 rad/s transition speed and a 0.85 kinetic friction ratio.

I evaluated the two actual locking functions at **314,082 matched input pairs**. This includes 311,904 reconstructed AC substeps across the original runs and two load interventions, plus 2,178 BobSim samples. The largest difference was 1.43 × 10⁻¹⁴ N·m or less. AC's extra numerical lock limit never engaged. [Shared inputs](results/identical_inputs.csv) · [Lua replay](results/lua_replay.csv)

| Comparison with baseline BobSim | Mean RMS difference in locking torque |
|---|---:|
| Original AC | 5.36 N·m |
| Give both functions the same shaft torque, retain their own wheel speeds | 5.49 N·m |
| Give both functions the same wheel-speed difference, retain their own shaft torque | 0.25 N·m |
| Drive AC with BobSim's two rear tire loads | 0.41 N·m |
| Drive AC with all four BobSim tire loads | 0.37 N·m |

The two single-input calculations isolate how the clutch responds. The last two rows are separate runs of AC, with the differential free to react. Each value is the mean of 12 within-run RMS errors. [Torque histories](results/lock_traces.csv) · [Time-step check](results/spin_integration.csv)

In the 36% left turn at 0.60 s, the inside wheel was spinning **1.26 rad/s faster** than the outside wheel in BobSim and **0.86 rad/s faster** in AC. The clutch sent 45.9 and 39.5 N·m, respectively, to the outside above an even split. The gap had already contributed about 10.7 N·m·s of extra yaw impulse in BobSim by then. The clutch torques nearly converged later. The earlier yaw accumulated.

## The handling follows the loads in both directions

Only the indicated vertical loads entering the tire and relaxation equations were exchanged. Each simulator still solved its own wheel speeds, motor, differential, suspension and body motion. This temporarily breaks the feedback from the recipient's suspension into those tire inputs. It is a sensitivity test, unsuitable as a driver calibration.

| Outward body sideslip | 36% left at +0.966 s | 32% right at +1.122 s |
|---|---:|---:|
| BobSim | 5.86° | 5.41° |
| BobSim using AC rear loads | 2.64° | 3.06° |
| AC | 2.73° | 3.28° |
| AC using BobSim rear loads | 5.98° | 5.74° |

In the left turn, BobSim carried 1,487 N at the rear and AC carried 1,561 N. Inside-rear longitudinal slip was **21.75% versus 9.78%**. Giving AC BobSim's two rear loads raised it to **22.03%**. Both rear tires matter. Replacing only the inside load in BobSim left 3.84° of sideslip. Replacing only the outside left 3.37°. [Same-time data](results/points.csv)

Across all 12 runs the mean absolute sideslip gap at the case-specific comparison points was **2.27°**. Replaying only AC motor output in BobSim left 2.25°. Exchanging rear loads reduced the gap to **0.16° in BobSim and 0.34° in AC**. All four loads reduced it to 0.08° and 0.25°. All four versions improved each of the 12 runs. At a fixed +0.60 s the original gap was 0.297° and the two rear-only interventions left 0.026° and 0.028°. [Sensitivity and counts](results/sensitivity.csv)

**Timing matters.** Matching rear loads only on entry and fading back over the first 60 ms of pickup left 2.33°. Starting the exchange after the 0.36 s pedal ramp left 0.18°. Fixed wheel-load offsets from independent maintenance-throttle runs, with no input from the subsequent power traces, left 0.29°.

For the six right pickups with an observed rotation marker in both original runs, AC was **93–219 ms later** (mean 159 ms). With BobSim's rear loads AC was **6–30 ms earlier** (mean 18.5 ms). In the 36% left turn AC had no marker through 1.56 s. With the rear swap it rotated at 0.885 s, close to BobSim at 0.924 s. [Full event windows](results/events.csv)

## Where the extra load comes from

1. **Vertical force convention.** At about 1.05 g with 1.23° roll, BobSim resolves part of its body-lateral tire force upward. This relieves about 51 N of the load carried by the tires. AC resolves contact forces relative to the road. Its correlation script adds a longitudinal normal correction and deliberately omits the lateral one. Across the 2,178 paired samples, the lateral projection tracks the observed 38–79 N **four-wheel sum** difference to 1.34 N RMS. This identifies the main source of the total gap. It does not say where every newton lands. [Vertical force budget](results/vertical_budget.csv)
2. **Static axle split.** On a straight coast AC already has 12.15 N more rear load. The sprung CG is 8.43 mm aft of the combined CG. The reduced pitch equation forms suspension moments about the combined reference without an explicit gravity moment for that offset. Adding the 18.75 N·m moment in isolation predicts a 12.10 N rearward transfer and leaves 0.05 N of the measured coast gap. In the maintenance turns AC carries **39.3 N more rear load left and 33.4 N more right**, including about 27 N from the larger total at nominal distribution. [Static check](results/heave_pitch.csv) · [Per-wheel split](results/bias.csv)
3. **Residual effects.** Matching the nominal yaw inertia alone left a 1.76° gap. Removing lateral support alone in BobSim left 0.72°. Adding the gravity moment alone left 0.90°. Combining the last two nearly matched the 36% left case but overshot the 32% right case, reaching 1.79° against AC's 3.28°. These effects interact. The remaining left/right load distribution and tire sign convention need review. [All variants](results/summary.csv)

## What I would change first

Keep the differential calibration fixed. Confirm static corner weights and the reference point for sprung gravity. Then check total vertical reaction, front/rear split and inside/outside loads on a flat steady turn and during pickup. Recheck both turn directions and steady understeer before applying a correction.

The same R20 equations reproduced the AC rear-force commands within 0.008 N at the recorded states. That establishes implementation agreement in the tested window. Both models can share physical errors. The 16-inch 43075 lateral fit uses 18-inch 43100 donor longitudinal and combined-slip behavior. Signed inclination left the fitted range on 5,382 of 8,688 rear-wheel samples. The inside front was below 197 N at every original comparison point. Both drivelines assume rigid shafts. Measured corner loads, wheel speeds and halfshaft torque are needed to judge the real differential and the real car. [Tire test](results/same_state.csv) · [Audit](results/audit.json)
