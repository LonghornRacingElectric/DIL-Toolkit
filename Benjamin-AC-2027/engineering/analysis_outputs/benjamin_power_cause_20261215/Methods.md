> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin 2027 | Diagnostic method

[Conclusion](README.md) · [Trace viewer (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Input provenance](provenance.json) · [Session checks](results/installation_check.json)

## Scope and clocks

The baseline is [the handling study](../benjamin_balance_20261215/README.md). Its captures and code are read-only study inputs. The two illustrative cases are 36% left and 32% right. Ten nearby cases test whether the result depends on those selections. These are chosen near-limit maneuvers, not independent physical test repetitions or a random sample of exits. The power, rack and tire conventions are the same as the original study. The 2027 medium setup is Fv43 / Rv60. Direct pedal, R20 hybrid at 12 psi, 100% flat pad grip, AC correlation enabled, right-side reflection off, no aero.

All pickups start at 16 m/s. Turn-in settles to ±18° handwheel and 4.8% pedal. Time zero here is the start of the 0.36 s throttle rise, 1.92 s after the original trial clock starts. The trial continues to +1.56 s unless stopped. The intervened sideslip trajectory is never shifted in time. Outward sideslip, yaw into the turn and slip angle into the turn are positive for both directions. Shaft speed difference uses inside minus outside, in rad/s.

[Markers](results/markers.csv) freeze each comparison time using only the original BobSim run. Ten use the confirmation tick 42 ms after the onset of a sustained rear-led rotation. Two use the final 6 ms tick before the first 5° outward slip crossing. Rotation requires outward slip ≥2° with positive growth over 60 ms, a greater load-weighted slip angle at the rear, and yaw beyond the geometric estimate for the instantaneous equivalent steering angle. The 5° warning alone is insufficient. [Timing](results/timing.csv) reports onset, not confirmation. Secondary checks use +0.36 and +0.60 s in every trial.

The [scoring code](diagnose.py) excludes points from the first tire slip angle beyond ±12.25°, longitudinal slip outside [−35%, +25%] or absolute body slip ≥8°. For load or motor replay, the donor recording also limits the usable interval. The recorded solver tail can extend beyond it. Events after the cutoff are unknown. A blank event time with `end=censored` is distinct from a completed trial without a marker. Low loads and inclination are flagged separately. All 12 baseline, two-way rear and all-wheel, motor, phase and fixed-offset cases reached the defined comparison points. Some exploratory modes had fewer usable cases. Check `n` before comparing.

## Which input changed

[Raw result differences](results/against_other.csv) always subtract the unchanged **other simulator**. Positive signed β error means more outward body slip than the target. [Summary](results/summary.csv) averages absolute point errors and per-case RMS errors with equal case weights. It includes only trials reaching the comparison time. [Traces](results/traces.csv) contains the two principal cases, including exploratory variants. [Points](results/points.csv) covers all cases and four clocks. Values labeled `Fz`, `rear_N` or `front_N` in load interventions denote the effective tire input. The additional `actual_rear_N` in AC is the underlying native axle load.

| Mode | Intervention |
|---|---|
| `original`, `base` | Archived run, then a repeat using the diagnostic harness with interventions off. |
| `R`, `A`, `F` | Prescribe both rear loads, all four or both front loads from the other simulator. BobSim interpolates 3 ms AC values with a cubic spline. AC linearly interpolates the 6 ms BobSim values. The AC logger verifies each effective input within 0.101 N. |
| `Rbefore`, `Rafter`, `Rhold` | In BobSim, switch from donor to native at pickup, native to donor at pickup, or native to donor at the end of the ramp. Transitions use a 60 ms raised cosine. |
| `Rself`, `Rhalf`, `Rfixed` | Replay BobSim's own rear loads, blend halfway toward the AC history, or add only the two fixed rear offsets from independent corner holds. |
| `M`, `D`, `Mi`, `Mo` | Impose the rear sum at unchanged instantaneous left/right difference, the difference at unchanged sum, inside only or outside only. |
| `T`, `B`, `L` | Per-wheel offsets measured on 50 pre-pickup samples from separate maintenance-pedal turns. Split into the change in total load distributed at nominal shares, the remaining fore/aft shift and the remaining lateral shift. Combinations sum those offsets. Scale by the absolute steering fraction during turn-in and hold constant during the pickup. `TBL` uses all four offsets. |
| `motor` | After pickup, give BobSim the actual AC motor torque times the final drive. Center each averaged drive command on its 3 ms interval. The differential input torque still accounts for rotor acceleration. |
| `z` | In BobSim subtract lateral-force support from the heave acceleration. In AC add the corresponding normal force at the CG in the instrumented test copy. |
| `p` | Include the sprung gravity moment about the combined CG in BobSim. Apply the opposite perturbation in AC. |
| `j` | Add the nominal remaining 12.23 kg·m² hub yaw inertia in BobSim. In AC change the compensation from 60% to 100%. Suffixes combine these changes. |

All load replays change tire force and relaxation inputs only. Native suspension and body degrees of freedom continue to evolve. The AC controller still uses the native tire load to map the radius correction for the wheel impulse. Prescribing a time history can suppress feedback. The fixed-offset, phase, self-replay, half-amplitude and reverse controls limit that ambiguity. No percentage of causation is inferred by adding the effects.

## Differential and force checks

[Lua replay](replay_lsd.py) extracts the released `prepare`, `patch`, `lock` and `rear` functions from the verified local script. It supplies recorded wheel velocities, spin, inclination, load, pedal-derived motor torque, flat road normal and grip. The tire states advance for 1.92 s before scoring. A wrapper records the inputs and output of the original lock function at 24 substeps per 3 ms. These are **reconstructed** substeps. The force, slip, target speed and wheel-impulse checks use separate recorded channels. [Independent dynamic check](drivecheck.py) also confirms that AC's next native tick tracks the commanded wheel speeds and planar forces. The instantaneous native force readout lags the command by one tick.

The no-brake wheel balance is `2 T_lock,in = J d(ω_in − ω_out)/dt − R (Fx_out − Fx_in)`. The sign for torque transferred to the outside is the opposite of `T_lock,in`. The clutch contribution to yaw impulse uses `2 b / R` times the time integral of that outward transfer, with `b` half the rear track. It omits changes in wheel heading, tire lateral forces, aligning moments and 3D reactions. The first study used wheel headings and native delayed force measurements. Its net tire moments answer a different question.

[Docker comparison](lsdbench.py) calls the exact `reference.lock_force` at each replay input and evaluates both laws at the recorded BobSim states. For the response comparison it interpolates BobSim torque and speed difference to the common substep clock. The single-input substitutions hold either wheel-speed difference or shaft torque at the BobSim value. The optional impulse split averages both substitution orders. [Lock traces](results/lock_traces.csv) give instantaneous values at each interval start and interval means. The cumulative yaw column reaches the end of that interval. The viewer averages pairs of 3 ms means over the preceding 6 ms.

[Integration check](results/spin_integration.csv) releases wheel spin to evolve independently from pickup, with hub motion, load and drive commands fixed. Zero in `from_steps` denotes the original 24-step replay reset to measured spin each tick. Other rows compare freely integrated spin at the listed resolutions. This isolates the substeps from the 3 ms contact update and the rest of the vehicle.

[Load budget](budget.py) projects the measured total body-lateral force into the reduced heave equation as `(m_s/m) tan(roll) ΣFy`. It records longitudinal and gravity terms, AC's normal correction, and residuals including transient motion. [Static check](loads.py) independently uses the sprung-to-total CG offset times sprung weight divided by wheelbase. [Tire check](tyrebench.py) evaluates the BobSim MF5.2 kernel at recorded AC rear states with mean effective slip. [Local force variations](results/local_forces.csv) change only load or longitudinal slip at frozen remaining inputs. These partial variations do not predict the complete response.

## Rebuild from the local study folder

Use Windows PowerShell with the adjacent baseline study, `Benjamin-AC-2027`, `BobDyn/BobSim`, the Round 9 evaluator, the original recordings, and the pinned Docker image. [Provenance](provenance.json) records source digests and host packages. Browser QA uses Playwright and Chrome. No stock BobSim Make target covers these exact substitutions. The narrow Docker wrapper uses read-only source mounts and disables the network.

```powershell
.\Rebuild.ps1
python verify_power.py --check
```

The rebuild uses saved AC runs and does not launch the game. The check expects exact sealed hashes. Use `python verify_power.py --live` only while AC is closed to compare the current files against the final restoration snapshot. Later user edits can invalidate that optional comparison. The [installation record](results/installation_check.json) covers one guarded staging abort before launch and two completed game sessions. Each session restored 103 saved paths. No private profile contents enter the archive.

The original diagnostic capture used the following commands. The runners skip existing captures. A new acquisition requires a separate study copy with empty recording directories, the original baseline, a closed game and the same installed release. AC tests temporarily change the private lab car and session settings and restore the previous profile on exit. Do not mix acquisitions in the sealed folder.

```powershell
.\Run-Diagnostic.ps1 -Run @('base,z,j,zj,F,R,A,Aj,M,D,Mi,Mo,Rj,Fj')
.\Run-Diagnostic.ps1 -Run @('base,z,j,zj,A,R,Aj','cross')
.\Run-Diagnostic.ps1 -Run @('p,zp,pj,zpj','drive36_L','drive32_R','coast')
.\Run-Diagnostic.ps1 -Run @('p,zp,pj,zpj','cross')
.\Run-Diagnostic.ps1 -Run @('TBL,T,B,L,TB,TL,BL,motor')
.\Run-Diagnostic.ps1 -Run @('TBL,T,B,L,TB,TL,BL,motor','cross')
.\Run-Diagnostic.ps1 -Run @('Rbefore,Rafter,Rhold,Rhalf,Rself,Rfixed')
.\Run-Diagnostic.ps1 -Run @('Rbefore,Rafter,Rhold,Rhalf,Rself,Rfixed','cross')
python ac_inverse.py check
python ac_inverse.py test base A R F z p j zp zj pj zpj
python ac_inverse.py cross A R
```

`Diagnostic.zip` includes the viewer, methods, derived telemetry, checks, hashes and code. The 318 solver recordings and 42 AC recordings stay in the workspace. `raw.sha256` covers those files and both AC manifests. `SHA256SUMS.txt` covers the distributable files, excluding itself. No game assets, profile backups or unrelated workspace files are bundled.
