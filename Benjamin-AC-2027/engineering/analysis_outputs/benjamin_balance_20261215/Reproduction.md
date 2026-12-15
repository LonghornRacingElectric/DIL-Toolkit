> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Reproducing the comparison

## Inspect the data without either simulator

Open `Report.html` in current Chrome or Edge. All data and code used by the viewer are embedded. The in-browser CSV loader uses the standard gzip decompression stream. The viewer works offline. Each telemetry export is checked against its corresponding file under `telemetry/`. The page shows both AC and BobSim on the original common timebase. Use **AC − BobSim** to magnify small differences. **Include excluded tail** reveals common samples beyond the scoring boundary.

`Telemetry.zip` contains paired CSVs, result tables, source scripts, report templates and provenance. It omits simulation binaries, user files, private session backups, the separate HTML viewer, raw engine buffers and independent raw simulation runs. The zip’s `contents.sha256` identifies every included file except the checksum list itself. Original raw data remain in `ac/` and `bob/` in the workspace and are indexed by `raw.sha256`. The main workspace also contains `SHA256SUMS.txt` covering the report, ZIP, sources and derived files.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\Report.html, .\Telemetry.zip
Get-Content -LiteralPath .\SHA256SUMS.txt -TotalCount 2
```

## Rebuild tables and viewer from the raw runs

Use the study directory inside the LHRe workspace. The scripts assume this layout relative to the workspace root.

- `analysis_outputs/benjamin_balance_20261215/` contains this study.
- `Benjamin-AC-2027/` contains the frozen benchmark, generated content, test harness and SHA manifests.
- `BobDyn/BobSim/` contains the 2027 vehicle, rack and dynamics models and the BobLib dependency.
- `analysis_outputs/bobsim_round9_20261129/tire.py` is the pinned R20 evaluator.

The tested host used Python 3.12, NumPy, pandas, SciPy and pywin32 on Windows. Headless QA uses Playwright Python with installed Chrome. Use the versions listed in `provenance.json`. Run with assertions enabled. The study never requires an older DIL as an input.

```powershell
.\Rebuild.ps1
python .\seal.py
```

The rebuild command recreates derived files from existing recordings and uses the pinned BobSim container for tire-force diagnostics. It never starts the game. `-SkipBrowserTest` is available for inspecting the calculations alone. Packaging requires the UI test result to match the report SHA. The default verification includes all maneuver selectors, channel presets, input scrubbers, seven window widths, no external HTTP requests and browser-downloaded CSV comparisons.

## Run new measurements

Use a fresh sibling directory under `analysis_outputs/` for a new experiment. Copy the study’s source, report template directory and Markdown files there. Keep the archived raw data and results intact. Existing captures are cached and the collector refuses to replace them. Changing physics or inputs requires a fresh data directory.

### BobSim

The coupled R20, limited-slip differential, exact driver commands and diagnostic interventions have no equivalent repository Make target. [Run-Bob.ps1](Run-Bob.ps1) runs only the named Python entry point inside the existing pinned Docker image. It disables networking, uses a read-only container root, mounts BobSim, the evaluator and the DIL source read-only, and writes outputs to this study. `targets.py` and `reference.py` check the source hashes, image ID, tire coefficients, road scaling and vehicle inputs. The BobSim Git revision is context only. File digests are the authority for this local study.

```powershell
.\Run-Bob.ps1 -Study trims
.\Run-Bob.ps1 -Study radii
.\Run-Bob.ps1 -Study transients
.\Run-Bob.ps1 -Study check_reference
.\Run-Bob.ps1 -Study projection
```

The fine time-domain benchmark uses SciPy BDF, a maximum step of 6 ms, relative tolerance 5×10⁻⁷, absolute tolerance 10⁻¹⁰ and a 41×41 nonlinear rack lookup. `check_reference` compares a 51×51 rack lookup, an independent DOP853 integration of selected cases and a separate right-side reflection experiment. The same force equations and commanded inputs remain in the independent integration.

Initial screening attempted held-pedal requests of 45, 55, 65 and 80% in both directions. Some full post-spin trajectories and a zero-pedal coast produced non-finite solver states during adaptive numerical differencing. Those failed full runs do not enter the data. The final design samples the transition more densely. The coast uses bounded numerical perturbations. The extended left-power, long-window and power-release cases use the same bounded-difference Jacobian and a terminal 10° body-slip event. A new 45% left case is included up to this stop. The other high-power screening inputs are excluded. Dynamics and tire coefficients were unchanged. The stricter 8° and tire-slip cutoffs govern scored data for **all** cases.

### Assetto Corsa

Use the installed Benjamin release and the same 64-bit AC and CSP build as the [recording manifest (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). Close active AC sessions before a real capture. Check the installation first. The default action only verifies hashes. Set `-Game` and `-Profile` if the local paths differ.

```powershell
.\Run-AC.ps1 -Group Check
.\Run-AC.ps1 -Group All
.\Run-AC.ps1 -Group Check
.\Rebuild.ps1
python .\seal.py --live
```

Alternatively run `Steady`, `Inputs`, `Circles` and `Controls` separately. The circle pilots, independent confirmations and any corrections run sequentially. The raw plots and tables use actual measurements, so close cases near a cutoff can change slightly on replay.

The collector creates a separate, temporary offline practice car, pad and input app. It disables force feedback and sound for testing. It checks for another session, starts its own process and verifies the process ID. Per-session backup and restore records stay outside the study under `tmp/benjamin-balance-20261215/` unless overridden with `-PrivateBackup`. Use a distinct private folder for another study and set `BB_TMP` to that folder for the live sealing step. The wrapper restores modified settings, logs and the session artifacts it tracks in a `finally` block, then verifies the original hashes. Only if an interrupted run has its own pending recovery record, use `.\Run-AC.ps1 -Group Restore` with the same path parameters. A separate check verifies the original installed car and pad. No private backup belongs in the exported workspace data.

## Analysis entry points

| Source | Responsibility |
|---|---|
| [experiment.py](experiment.py) | Desired driver inputs, angle sets, power brackets, controls and repeats |
| [ac_lab.py](ac_lab.py), [circles.py](circles.py) | Isolated AC sessions, instrumented measurements, radius pilot and independent confirmation |
| [trims.py](trims.py), [radii.py](radii.py), [transients.py](transients.py) | Baseline equilibrium and open-loop BobSim jobs |
| [check_reference.py](check_reference.py), [projection.py](projection.py) | Independent numerical and convention controls |
| [samples.py](samples.py), [compare.py](compare.py), [events.py](events.py) | Channel definitions, clock and input checks, scoring, warning detection and time histories |
| [steady.py](steady.py), [relative.py](relative.py), [capacity.py](capacity.py) | Gradients, steering curves, vertical identity and force replay |
| [rotation.py](rotation.py), [actions.py](actions.py), [pulse.py](pulse.py), [moments.py](moments.py) | Rotation confirmation, brake lock, throttle release, same-time snapshots and tire yaw impulse |
| [controls.py](controls.py), [audit.py](audit.py) | Sensitivities and independent validation of exported samples |
| [make_report.py](make_report.py), [test_report.py](test_report.py), [seal.py](seal.py) | Viewer, offline QA, integrity lists and telemetry ZIP |
