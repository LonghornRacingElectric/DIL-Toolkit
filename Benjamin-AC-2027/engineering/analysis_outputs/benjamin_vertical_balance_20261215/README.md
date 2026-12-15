> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 | Which wheel loads should we trust?

[Inspect the 144 paired turns (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Methods and reproduction](Methods.md) · [Checks](results/audit.json) · [Source hashes](provenance.json)

**Use AC as the stronger reference for total road-normal force and static axle balance. Keep the current DIL and differential calibration unchanged while the reduced BobSim equations are reviewed.** The evidence also favors AC for the rear axle total during throttle pickup. Individual wheel loads and the real oversteer threshold remain unverified.

I compared the recorded AC sessions with new instrumented runs of the same coupled 14-DOF BobSim benchmark. Both used Benjamin's 2027 R20 configuration without aero. These results apply to the reduced Python model. Full BobLib/Modelica and the physical car were outside this test.

## Checks against mechanics

| Quantity | Independent expectation | Assetto Corsa | Reduced BobSim |
|---|---:|---:|---:|
| Rear load at rest | 1,364.4 N | 1,364.4 N | 1,352.3 N |
| Total in the 16 m/s, 18° left turn | 2,526.6 N | 2,526.6 N | 2,477.8 N |
| Mean absolute difference from weight, 144 steady turns | Near zero | 0.14 N | 59.37 N |
| Same check, 41 pairs inside the fitted tire load range | Near zero | 0.09 N | 36.87 N |
| Mean total tire load error during 12 throttle pickups, accounting for vertical motion | 0 N without artificial forces | −5.3 N | −57.8 N |
| Mean rear load minus a quasi-static pitch estimate during those pickups | Approximately zero | −4.1 N | −43.6 N |

The steady comparison uses each model's actual lateral acceleration at the same speed and handwheel angle. The first example reached 1.025 g in AC and 1.030 g in BobSim. All eight tire loads were within 197–1,207 N. The final row uses a shorter, common time window and a simplified pitch model. It carries less weight than the whole-car checks. [Static AC](results/parked_ac.csv) · [Static BobSim](results/static_test.csv) · [Steady summary](results/steady_summary.csv) · [Paired values](results/paired_steady.csv) · [Moving balance](results/dynamic.csv) · [Pitch estimate](results/longitudinal.csv)

## Why the reduced model loses tire load

On a level road with no aero or other support, the four normal reactions sum to the weight plus the rate of change of total vertical momentum. Suspension jacking can redistribute the reactions. Internal forces cancel for the vehicle as a whole. [MIT, equations 10.4.9 and 10.4.10](https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/mit8_01scs22_chapter10.pdf#page=7)

- **In a turn**, the reduced model (`../../BobDyn/BobSim/_0_Utils/dyn_py/models.py#L242`, external input) combines road-vertical tire compression with shear oriented along rolled body axes. Part of the lateral tire force then acts upward. That relieves the tire springs by roughly 46 N at 1 g, rising approximately with the square of lateral acceleration. Across 144 turns, the lateral term alone accounts for the load deficit to within 0.69 N. I traced the lower loads directly into the [R20 tire evaluation](../../Benjamin-AC-2027/tools/reference.py#L62). A change of telemetry labels cannot correct this.
- **At rest**, the nominal preloads already give the specified 54% rear weight. The pitch equation (`../../BobDyn/BobSim/_0_Utils/dyn_py/models.py#L274`, external input) takes moments of the sprung reactions about the combined CG. The sprung CG sits 8.43 mm aft. With zero tire shear, the model generates +18.75 N·m at the nominal pose. The missing sprung-weight moment would supply −18.75 N·m. The model instead settles with 12.09 N too little rear load.

## What AC still gets wrong

AC's [correlation code](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua#L483) deliberately adds forces. During the 12 pickups it supplies 5.42 N upward on average. Accounting for this leaves a mean vertical balance residual of +0.10 N. Seven archived runs with correlation disabled each closed within 0.08 N without that term. This establishes where the missing support went. The artificial force still changes the tire loads a driver experiences.

The script also pushes laterally near the CG. Its extra roll couple averaged 2.05% of the lateral inertial roll moment in the 144 turns. This percentage describes a moment. The size of the individual wheel load errors remains unknown. At 16 m/s and 18° left, the front took 55.27% of side-to-side load transfer in AC and 55.36% in BobSim. A close fraction can coexist with different absolute loads. [Roll budget](results/ac_roll.csv) · [Transfer split](results/lateral.csv) · [Calibration choices](../../Benjamin-AC-2027/docs/Calibration.md)

## Decision for the DIL

The [earlier load swaps](../benjamin_power_cause_20261215/README.md) showed that lower rear loads led to more inside-rear slip, more differential torque to the outside and earlier rotation. The current checks give an independent reason to distrust that extra rotation as a calibration target. The earlier two-term intervention also overshot one direction. A constant load adjustment would hide the dependence on acceleration and roll.

1. Resolve road-tangent and road-normal forces consistently through the body and upright equations. Use a consistent reference for sprung weight, inertia and moments. Keep the R20 and differential parameters fixed.
2. Recheck parked corner weights, both steering directions, total vertical impulse and rear axle load before comparing slip, differential transfer or yaw.
3. Isolate AC's artificial frame forces from its other corrections. Validate individual wheel loads against measured corner weights and calibrated suspension or wheel-force data before claiming real-car accuracy.

No car files, calibration parameters or simulator sources changed in this audit.
