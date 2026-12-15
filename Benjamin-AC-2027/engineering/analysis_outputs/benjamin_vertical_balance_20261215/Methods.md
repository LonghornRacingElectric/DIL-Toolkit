> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Road-normal force audit | Methods and reproduction

[Engineering decision](README.md) · [Interactive comparison (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Data sources](provenance.json) · [Checksums](SHA256SUMS.txt)

## Scope and reference

The reference is independent force and moment balance for the specified no-aero car on a level surface. The comparison uses the [frozen vehicle data](../../Benjamin-AC-2027/inputs/vehicle.json), 257.64046616 kg including the driver, 226.796185 kg sprung, 1.5494 m wheelbase, nominal 0.2921 m CG height, 46% front, 54% rear and 9.80665 m/s². This yields 2,526.589877 N weight. Forces in the report are positive upward. Left steering is positive. Angle controls show handwheel degrees.

The [original study](../benjamin_balance_20261215/Methods.md) provides the paired 2027 Fv43 / Rv60 runs with 12 psi R20 tires. AC used 64-bit offline practice, CSP 0.2.11, direct pedal inputs, default correlation enabled and right-side reflection disabled. The AC data in this test come from the saved recordings. The [previous diagnosis](../benjamin_power_cause_20261215/Methods.md) defines the near-limit cases and comparison times. New BobSim simulations use the same coupled reduced Python equations as the DIL build. No calibration or source changes were made.

## Whole-car check

Write N for the sum of four normal forces, Pz for vertical momentum including the unsprung masses, and C for other upward external force. Then

```text
N + C − M g = dPz/dt
tire-only error = mean(N) − M g − [Pz(end) − Pz(start)] / duration
balance residual = tire-only error + mean(C)
```

This follows from [Newton's momentum equation for a system, MIT 8.01SC section 10.4](https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/mit8_01scs22_chapter10.pdf#page=7). The tire-only value answers what a car supported solely by the road would require for the observed motion. The second value asks whether the applied forces explain that motion. At steady height the physical target is N = M g when C = 0. During a transient the total can differ physically from weight. Jacking changes corner distribution through internal reactions.

### Reduced BobSim

[physics.py](physics.py) records the loads passed to the [reference tire law](../../Benjamin-AC-2027/tools/reference.py#L56) and the output of the original solve. Each corner is checked against the tire preload minus stiffness times vertical displacement and damping times vertical velocity, limited below by zero. Sampled tire input and reported load must be identical. The unprojected normal force enters the transient relaxation lengths and Magic Formula. The vertical compliance equations (`../../BobDyn/BobSim/_0_Utils/dyn_py/models.py#L1054`, external input) use road heights and wheel heights. The force assembly (`../../BobDyn/BobSim/_0_Utils/dyn_py/models.py#L242`, external input) rotates the shear forces through steering and uses them in the tilted body axes.

For a body-to-world rotation R, let u be row three of R. Let X and Y be the summed body shear components. Let M_s and M_u be sprung and total unsprung mass. Let U be the sum of unsprung masses times their vertical accelerations. The translation and reaction equations (`../../BobDyn/BobSim/_0_Utils/dyn_py/models.py#L1095`, external input) use total mass along body x and y, sprung mass along body z, and equal and opposite geometric link forces. Substitution gives this identity while all four wheels are loaded.

```text
Pdot_ref = M_s u · (dv_body/dt + omega × v_body) + U
N − M g − Pdot_ref =
    − (M_s / M) (u_x X + u_y Y)
    − (u_z − 1) (N − M_u g − U)
```

The reference point is the combined CG in the nominal pose. To estimate physical momentum at the sprung CG, add M_s times the rotated vertical component of the angular and centripetal acceleration of the offset. This changes the 12 mean pickup errors by at most 0.0069 N each. The measured quasi-steady deficit divided by lateral acceleration in g squared ranges from 45.21 to 46.04 N. At 16 m/s and +18° the lateral term is 49.24 N, the longitudinal term is approximately zero and the cosine term is −0.48 N. These yield a 48.76 N deficit.

Rotating an already assembled vector as if all three entries were body components gives 2,533.2 N in that case. This is recorded as `world_vector_z_N`. The scalar loads actually passed into R20 add to 2,477.8 N. A body-frame formulation is permissible when all directions and inertial terms are transformed consistently. Merely rotating the output leaves the tire inputs and mixed force path unchanged.

### Equilibrium and static moment

[equilibrium.py](equilibrium.py) reconstructs each original steady state from the saved jounce, wheel loads, wheel speeds, slip angle, roll, pitch, yaw rate and drive torque. These values seed a new nonlinear solve. The largest change in a wheel load is under 0.000001 N. The unwrapped 14-DOF model with the same tire forces reproduces the relevant accelerations. [BobSim stationary turns](results/bob_steady.csv)

The separate standstill test sets tire shear to zero and solves for heave, roll, pitch and four upright heights. At the design pose the full-vehicle vertical reactions have essentially zero external pitch moment about the combined CG. The sprung-reaction moment about the same point is +18.74644 N·m. The sprung CG lies 0.008428736 m aft, so its weight contributes −18.74644 N·m. This term is absent from the reduced body's equation. The corresponding nominal rear shift is 18.74644/1.5494 = 12.10 N. Allowing the contact positions and CG to move gives an estimated settled rear target of 1,364.15 N, still well above 1,352.27 N. The estimate puts upright masses at the hub centers. [Test states](results/static_test.csv)

In AC the [archived compliance test (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) contains four quiet intervals with no applied test forces or torques. The first is 0–0.20 s. All four rear means are within 0.05 N of the specified rear weight. A small total offset near 0.078 N persists. Its origin was not identified. [Intervals and corner weights](results/parked_ac.csv)

### Turn and pickup selection

[measure.py](measure.py) reads 48 primary AC turn recordings, each with three 0.68 s plateaus of 226 or 227 frames, and two groups of 24 control plateaus. The 144 primary pairs match speed and handwheel setting in both directions at 10, 16 and 22 m/s. The graph uses each model's own steady speed times vertical yaw rate divided by g. Its ordinate uses mean normal force less weight. The largest absolute momentum correction in AC is below 0.38 N. The 41-pair filter requires all four plateau means in **both** models to fall in 197–1,207 N. Inclination, slip and the fit quality of the 18-inch donor combined-slip data are separate issues. The 24-pair filter limits both accelerations to less than 1 g. The filters are descriptive.

[Dynamic checks](results/dynamic.csv) use 20 rerun BobSim histories, 20 archived default AC histories and seven AC controls. The 12 pickups begin at 1.920 s and end at the [previously defined times](../benjamin_power_cause_20261215/results/markers.csv), 0.702–1.482 s later. No time shift or scaling was applied. Each case has equal weight in the mean. The 12 cases are selected near-limit tests. The means describe these cases only. Three pickups, braking, slalom and two ramps have correlation-off controls. Those controls change several script features at once.

Force integration uses the trapezoid rule at 3 ms for AC and 6 ms for BobSim. AC vertical momentum comes from world-projected body velocity at the sprung CG and four recorded hub velocities. BobSim uses the same physical quantities reconstructed from the state. The mean error from solved accelerations and the integrated result in BobSim agree to 0.00005 N on the pickups. A second check uses only the vertical positions and forces. With Z the sum of mass times vertical position, integrate Z″ against sin⁴(πt/T) by parts twice. The end terms vanish. The resulting center-weighted means confirm the difference without differentiating velocity. [Signals at 6 ms for inspection](results/traces.csv) · [Full AC plateau checks](results/ac_steady.csv)

### Axles and roll

[transfer.py](transfer.py) checks the nominal rear reaction against 0.54 M g + M a_x h / L using each simulation's own forward acceleration and nominal geometry. This is the flat, drag-free case of the [two-axle moment balance](https://www.mathworks.com/help/autoblks/ref/vehiclebody1doflongitudinal.html). The common pickup window is 0.540–0.690 s after pedal onset. Pitch span stays below 0.011°. The estimate ignores contact migration, changing CG, angular momentum including rotating wheels and pitch angular acceleration. The small angle span alone cannot rule out these effects. The result is a plausibility check. The front transfer fraction uses half of each axle's outside-minus-inside load as the transferred amount.

[roll_check.py](roll_check.py) reconstructs AC's [frame correction](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/runtime/content/cars/lhre_benjamin27_r20/data/script.lua#L483) and checks it against the logged channels. Prior-tick pose and hub geometry correspond to the returned contact points and forces, as in the [rack analysis](../../Benjamin-AC-2027/checks/rack.py). Project the applied lateral correction onto the horizontal left axis. Its added roll demand for the observed acceleration is minus its height above the road times its lateral force, plus each hub's lateral offset times its extra upward force. Sign-align by turn direction. Use measured contact locations and the total CG, including hub positions. At 16 m/s and +18°, the lateral correction is 52.98 N outward. The script contributes 15.52 N·m against a lateral inertial moment of 753.92 N·m. The remaining moment difference is 2.26 N·m. The analysis does not identify every angular momentum term or validate the split on the real car. [Full budget](results/ac_roll.csv)

## Reproduction on this workstation

Run from this directory in PowerShell with the original workspace sources and archives present. [Provenance](provenance.json) records source digests and the host versions. The report test uses Playwright and local Chrome. No game startup or simulator installation is necessary. The custom instrumented solve has no matching Make target. [Run-Physics.ps1](Run-Physics.ps1) runs the pinned BobSim Docker image directly with no network, read-only input mounts and a writable study directory.

```powershell
# Check input digests, output digests and numerical assertions without changing results.
python .\verify.py --check

# Recompute the tables and offline viewer from the instrumented files.
.\Rebuild.ps1 -UseSavedStates

# Repeat the instrumented Docker simulations and the entire comparison.
.\Rebuild.ps1
python .\verify.py --check
```

[verify.py](verify.py) checks the original recordings, earlier study manifests, AC release, BobSim inputs, numerical identities and output hashes. [Browser checks](results/browser_check.json) cover every displayed table value for the three filters, seven widths, click selection, offline operation and script errors. Two full runs reproduced the 20 time histories and both equilibrium tables byte for byte. A final rebuild reproduced all 31 CSV files and the HTML.
