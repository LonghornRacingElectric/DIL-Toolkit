> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin R20 DIL feasibility

[Open the interactive report (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) in a browser. It contains all graph data and works offline. This is an independent comparison of rFactor 1 and the original PC Assetto Corsa. The analysis uses the frozen BobSim vehicle and tire, native rFactor telemetry, stock SDK definitions and public documentation. No previous AC build or telemetry entered the study. No AC car was driven. Files here are research artifacts and do not install a car.

## Evidence levels

- **Measured game response** comes from the existing [rFactor runs (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). The reference is no-aero BobSim 2027 Fv43 Rv60 on the medium setting. See [baseline.json](results/baseline.json) for independently recomputed wheel-load, steering, yaw and brake comparisons. The [rFactor validation (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) uses inverse dynamics for longitudinal force. The SDK does not measure it directly.
- **Serialized table error** comes from [pure_slip.csv (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). It measures the fitted rFactor tire file against the same R20 at held-out loads, ahead of thermal, combined-slip, force feedback and chassis dynamics.
- **Physics requirements** use independent simplified models and one-at-a-time sensitivity changes. None is an implementation of the closed AC solver. Neither observed rFactor behavior nor an offline fit measures transfer to the physical car.
- **Interface evidence** comes from the stock Kunos SDK example and installed CSP declarations. [sdk.json](results/sdk.json) contains only versions, field locations and file digests. The code reads specifically named SDK paths and the patch binary version. It does not inspect installed car folders, sessions or profiles.
- **Numerical implementation** is a clean offline Lua translation of the reference force law. It can be used to test feasibility before any game work. There are no AC callbacks or force adapters here.

## Reproduction

Use a directory two levels below the LHRe workspace root. Preserve the measured timing run by copying the source files to a fresh sibling before regenerating outputs. The reference and sensitivity passes use the local pinned BobSim Docker image, network disabled and source mounts read-only. BobSim has no Make target for these custom force exports or inverse-turn perturbations. The two launchers invoke just the relevant script in that image. Other steps consume the serialized outputs on Windows.

Tested with Python 3.12.10, NumPy 2.4.6, SciPy 1.17.1, pandas 3.0.2, Lupa 2.8 and Node. The Lupa wheel supplies LuaJIT 2.1 and PUC Lua 5.1. The study used a temporary dependency directory. A compatible environment can run the following commands from the study directory.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH=(Resolve-Path '..\..\tmp\benjamin-ac-feasibility\deps').Path
& .\reference.ps1
& .\sdk_audit.ps1
python bench.py
python compare.py
python shape.py
python stability.py
& .\sensitivity.ps1
python report.py
python validate.py
node check_ui.js
```

To verify a second independent rerun, execute `python recheck.py <second-run-directory>` after rendering both reports. Regenerate the first with `python report.py` to link the check. The supplied [reproduction check](results/verification.json) records 27 identical deterministic files and separately lists the measured timings. No second run is needed to explore the saved data.

The Docker launchers check the image ID. The source pass also pins the 2027 YAML, hybrid TIR, evaluator, parser, transient model and rFactor manifest. The sensitivity pass checks linkage and differential files against the original benchmark. A changed revision requires a new comparison. Full provenance is in [source.json](reference/source.json), [bench.json](results/bench.json) and [turns.json](results/turns.json). Source paths and original runs are local to this workspace. The optional SDK audit accepts a `-Game` path.

## R20 reference

The hybrid provenance (`../../analysis_outputs/r20_mf52_build/hybrid/README.md`, external input) explains the 16×7.5-10 Hoosier 43075 at 12 psi on a 7-inch rim. Its lateral, camber, moment, radius, vertical stiffness and lateral relaxation data come from TTC Round 9 runs 2, 4 and 6. The 18×6-10 Hoosier 43100 on the same rim at the same pressure supplies drive and combined behavior from runs 72 and 73. Longitudinal relaxation is estimated. The file sets rolling torque to zero. Its donor-derived signed offsets need vehicle correlation.

[reference.py](reference.py) reads the same TIR (`../../BobDyn/BobSim/_0_Utils/tire_templates/Round9_Hoosier_43075_R20_16x7p5_10_7in_12psi_MF52_Hybrid.tir`, external input) and uses [the full signed evaluator (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). It applies 0.6225437130779028 exactly once to PDX1, PDX2, PDY1 and PDY2. The resulting parameters already include the road scale. Applying another road factor to those forces would double count it. This is a dry, fixed-condition target.

- Re-evaluate the 2,328 road and 2,710 calibration samples. Maximum difference to rounded stored values is less than 5 × 10⁻⁹ in SI units.
- Generate 8,192 scrambled Sobol samples with seed 27012 over 197–1,207 N, ±12.25° slip angle, −35% to +25% longitudinal slip, 0–4° model camber and 3–42 m/s. Add 288 edge, noncontact and low-load cases. Sampling a declared domain only checks implementation consistency.
- Locate zero-camber lateral peaks on the odd part [Fy(α) − Fy(−α)]/2, sampled to ±12° in 0.01° steps. Search both signs of longitudinal force with a 0.0001 slip increment. [peaks.csv](reference/peaks.csv) marks maxima at the grid boundary. Report those as boundary values. The strongest lateral measurement coverage is about 222–1,112 N.
- Compute dFx/dκ, dFy/dα and dMz/dα with centered differences of 10⁻⁶ in absolute slip or radians. The quoted small-slip trail is −(dMz/dα)/(dFy/dα). It varies from about 10.6 to 42.4 mm over the five stations. It does not include steering-axis geometry. See [slopes.csv](results/slopes.csv).

## Tire comparison

Each relative RMS score is 100 ‖estimate − reference‖₂ / ‖reference‖₂. Samples have equal weights, so high-force errors contribute more than small-force errors of the same percentage. There is no division by individual near-zero measurements. The pure-slip test loads are 300, 650 and 1,000 N. Five other loads, 222, 445, 667, 890 and 1,112 N, define the calibration stations. These sets are disjoint. Diagnostic models were explored on these data, so the results are conditional engineering comparisons.

**Lateral.** [shape.py](shape.py) scales the odd 667 N curve to unit peak. Each candidate multiplies by load times linearly interpolated peak friction. The peak-only candidate keeps the angle axis fixed. A second candidate matches the peak angle by horizontal scaling. For a stiffness correction, define s(F) as local cornering stiffness divided by peak force, normalized to the value at 667 N. The one-term version fits a straight line through s(667) = 1 by least squares. Multiply the angle by 1 − 0.2690166(F/667 − 1). A separate tapered form interpolates s(F) and multiplies the angle by 1 + (s(F) − 1) max(0,1 − (α/6.72°)²). This makes the adjustment vanish at the nominal peak. These are hypotheses about the needed shape freedom. They cannot establish what AC's flex setting does. All scores include the signed force offsets. See [lateral_scores.csv](results/lateral_scores.csv) and [all 72 comparisons](results/lateral_shape.csv).

**Longitudinal.** [compare.py](compare.py) groups each pair at identical load and absolute slip into [positive drive force, magnitude of negative braking force]. Under a shared shape and constant brake ratio b, a predicted row is a[1,b], with a free separately at every point. The optimal a is (drive + b × brake)/(1 + b²). The smallest singular value of the 51 × 2 target matrix is the minimum residual norm for this rank-one model. The least-squares direction is positive. [longitudinal.csv](results/longitudinal.csv) reports separate optima by slip range, one fixed full-sweep optimum and independent per-load optima. Six unpaired brake points incur zero error in the full test. This intentionally optimistic calculation is fitted on the scored data. It is conditional on identical longitudinal slip conventions, fixed surface and pressure, zero camber and zero slip angle.

A different internal slip denominator could change the pairing. [slip_conventions.csv](results/slip_conventions.csv) checks four hypothetical definitions over a dense common transformed interval 0.001–0.200. For q = |Rω − V|/D with D = V + c(Rω − V), invert to κ = q/(1 − cq) in drive and −q/(1 + cq) in braking. Use c = 0, 1, 0.5 or direction-specific 1/0. These sample different physical states from the rFactor table. The study assigns no formula to AC.

**Combined.** At fixed load, camber and signed angle, replacing Fy(+κ) and Fy(−κ) by their midpoint is optimal if that law cannot distinguish drive and braking. At zero camber and ±3°, ±6° and ±12°, the relative RMS residual is 8.82% over the three test loads and |κ| = 5%, 10% and 15%. A separate sign decomposition of the drive-minus-brake difference uses [Δ(α)+Δ(−α)]/2 for its even part. That part accounts for 99.93% of the squared difference on this grid. The effect largely behaves like an offset. Avoid interpreting the +6° example as a universal loss of grip in braking. The result is tire-frame dependent. [Sign decomposition](results/sign_decomposition.csv) · [Paired forces](results/combined.csv).

## Vehicle and wheel sensitivity

[sensitivity.py](sensitivity.py) imports the archived rFactor comparison's [steady solver (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and [driveline extension (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) in the pinned Docker image. Source files are mounted read-only. For each of the 13 observed cases it fixes speed and signed yaw. A lookup provides the seed. The nonlinear linkage model solves the 14 equilibrium equations, with no aerodynamic force. The extension adds tire Mz about the road normal and BobLib clutch locking with a rigid driveline. The extension is a sensitivity formulation. It is not a full Modelica simulation or a model of steering hardware. Wheel camber sign follows the same conversion to the tire evaluator as the rFactor comparison.

Each variant changes only the listed effect in that solver. The shape variants replace the odd, pure lateral, zero-camber force. They preserve other terms by adding the difference between the new curve and the original odd curve at the same slip angle. Front angle changes rescale only the lateral-force argument. The no-camber case sets the force evaluator's camber input to zero. Angle, load and alignment changes following re-equilibration are retained. Zero locking and omitted Mz are independently cross-checked against stored solves. Every variant converged. See [turns.csv](results/turns.csv) for results in all 195 cases and [steady_sign_sensitivity.csv](results/steady_sign_sensitivity.csv) for fixed-state diagnostics. Negative tire camber occurs in 28 of 52 extended reference states, outside the TIR's declared range. No claim is made about the accuracy of those extrapolations.

[stability.py](stability.py) tests a single free wheel on a fixed-speed hub. It uses the TIR radius for both force and velocity, linearized stiffness C, fixed load, no brake or drive torque, Vₑ = √(V² + 0.5²), relaxation length σ, step h = 0.003 s and wheel inertia J. With a = exp(−h Vₑ/σ), b = R(1−a)/Vₑ and d = h R C/J, the relaxed slip perturbation becomes κ′ = aκ + bω. A fresh-force operator split uses ω′ = ω − dκ′. The delayed example uses ω′ = ω − dκ. Spectral radii below one indicate local asymptotic decay. The script checks both matrices by finite differences of nonlinear Lua updates, then compares exact linear integration and eight substeps. [Full results](results/stability.csv) are illustrative. The actual AC integration order, normal-load response and wheel coupling are unknown.

## Offline Lua and future integration

[r20.lua](r20.lua) takes the scaled coefficients and returns Fx, Fy, Mx, My, Mz in SI units. Slip angles and camber are radians, longitudinal slip is a fraction. Its optional state update integrates the positive-coefficient branch of the frozen BobLib transient model for held load, speed and camber. [bench.py](bench.py) compares 8,000 time steps to analytical solutions. At 667 N and zero camber the relaxation lengths are 0.19635 m longitudinal and 0.31082 m lateral. The steady vehicle study uses the static force law. Avoid filtering slip twice if a game channel is already relaxed.

[run_batch.lua](run_batch.lua) consumes all five outputs and processes all 8,192 scattered inputs per loop, in groups of four. Timings are medians of 11 warm batch averages per mode using Lupa, excluding Python input preparation, game scheduling, contact solving and feedback. These are throughput measurements. Frame deadlines are untested.

For a CSP experiment, confirm that physics-rate measurements correspond to the same contact sample as the applied force. First test an isolated known force with and without the native response. Record the contact load, position and normal, local hub velocity and angular speed, physical slip, force and moment vectors, rack torque and driveline torques. Compare measured acceleration and spin torque to the applied impulse. Keep the normal force and road contact valid. Avoid stacking the full MF tire over the built-in one. Preserve the steering-axis moment arm and add only the missing aligning torque. Recheck low-speed blending, a free front under braking, both rear wheels under drive, and the first contact after unloading. Abort the correction path if the update timing or torque balance cannot be established.

The [report sources (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) link the public rFactor, AC, Monash and CSP references. The exact installed physics declaration paths and line numbers appear in [sdk.json](results/sdk.json). The installed example tire version is 7. The original AC v10 parameter discussion relies on published community characterization and the Kunos release notice.
