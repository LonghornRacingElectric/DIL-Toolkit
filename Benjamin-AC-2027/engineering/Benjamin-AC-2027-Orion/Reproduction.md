> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Reproduction and recovery

Use a 64-bit Windows machine. Keep the contents of this folder together with the original [Benjamin DIL](../Benjamin-AC-2027/README.md). All commands below run from this folder in PowerShell. Keep Python assertions enabled.

## Check the installed version

Run `python install.py --check`. It compares the ZIP, extracted files and installed files with [the manifest (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). The expected state is `release`. The earlier 48-file Benjamin car without the audio app is `original`. The script rejects unknown files or edits. This includes extra skins or files an AC tool adds after a drive.

### Recover the earlier car

1. Close the driving session. Close Content Manager if it is editing the car.
2. Run `python install.py --check`. If it reports unknown edits, save and review those edits separately before continuing.
3. Run `python install.py --restore`. The program locates an exact copy in `backups/before-install-*/` and saves the outgoing car and sound app in `backups/before-restore-*/`.
4. Run `python install.py --check` again. The expected state is `original`. Run `python install.py --install` to return to the new version.

The switch uses the standard Steam path unless `BB_AC` points to another AC root. It requires a matching track, a known car and the same volume for game and backup. It only switches `content/cars/lhre_benjamin27_r20` and `apps/lua/Benjamin27Audio`. It leaves the pad in place. `python test_install.py` uses a throwaway game tree to check an interrupted copy, unknown edits, repeat operations and an exact restore.

### A separate simulator PC

Use a working AC install with CSP 0.2.11, extended physics and Lua apps available. Keep a copy of any existing folder with one of the names below outside the game. Extract the ZIP at the AC root. Preserve the directory layout. Copy each complete folder into the matching parent directory.

| Folder in the archive | Purpose |
|---|---|
| `content/cars/lhre_benjamin27_r20` | Benjamin car, display, seven sound samples and geometry |
| `content/tracks/lhre_benjamin27_lab` | Original LHRe dynamics pad |
| `apps/lua/Benjamin27Audio` | Player sound app, restricted to Benjamin’s car ID |

Check the archive digest in [SHA256SUMS.txt (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip). For a fresh install, the copy you saved outside the game is your rollback copy. This project has no game patcher, native audio bank or controller driver.

## Build from the source assets

The clean rebuild used Windows, CPython 3.12.10, Node 24.18.0, meshoptimizer 1.3.0 and the versions in [requirements.txt](requirements.txt). Font rasterization, OpenGL visibility and texture compression may differ on other platforms. Use the same build environment for byte comparisons.

1. Keep [the earlier car ZIP (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and its unpacked tree intact. Its digest begins `9ea43b3a986cca72`. The scripts also read `inputs`, `tools` and `checks` in that project. Set `BB_WK` if it is in another directory.
2. Put the main export, `Orion_BeamNG_partial.glb` and `active_parts_without_glb_geometry.csv` in `../computa_outputs/orion_beamng_20261209` or set `OR_CAD`. The GLB must match `Orion_BeamNG.glb` in the export ZIP. Its local name reflects the partial CAD assembly.
3. Put the dash and steering archive and the extracted wheel and dash GLBs in the adjacent `orion_dash_20261210` folder. Check the exact names and hashes in [geometry_sources.json](reports/geometry_sources.json).
4. Set `OR_CLIP` to the COTA `GX010160.MP4` file. Set `OR_UTA` to the UTA `GX010157.MP4` file. The default search checks `OR_TMP/onboard`, then Downloads. The [source table](reports/sample_sources.json) contains SharePoint URLs, file digests and each cut in seconds.
5. Keep [preview.jpg (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) and [livery.png (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) as fixed build inputs. The first is an AC screenshot of the final car geometry. The second comes from the car number artwork. Regenerating an AC screenshot can alter the archive digest.

Install project dependencies in a separate environment. `OR_TMP` defaults to `../tmp/orion-ac-20261215`. The build expects the Node module under `OR_MESH/node_modules/meshoptimizer`.

```powershell
py -3.12 -m venv .venv
$python = Join-Path $PWD '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
$env:OR_MESH = Join-Path $PWD '.venv\mesh'
npm.cmd install --prefix $env:OR_MESH --no-save --ignore-scripts meshoptimizer@1.3.0
& $python rebuild.py
```

[rebuild.py](rebuild.py) creates a fresh scratch directory. It checks the original car, loads and culls the GLBs, simplifies the meshes, generates the rig and textures, binds the native tire shader, and verifies the part provenance. It extracts both audio streams and the GoPro speed data, tracks motor order, builds loops and exercises the Lua mixer. It stages the driver ZIP in scratch and compares all 64 files and the ZIP digest with `out`. It never installs the result or edits BobSim.

### Geometry decisions

The source assembly has mixed revisions. The [75 records with no visible GLB primitive](reports/orion_missing_geometry.csv) include possible references, hidden items and export omissions. Treat the supplied dashboard as a candidate. The exterior, mirrors, steering mount, eye point and driver pose are simulator fits. The mounted wheel profiles are scaled to Benjamin’s R20 envelope. Procedural parts include the low-cost pilot, lamp, dash screen, mirrors and cooling detail.

[reduce_mesh.py](reduce_mesh.py) favors visible exterior surfaces and the driver view. [geometry.py](geometry.py) groups parts by transform and material. [details.py](details.py) builds the tire surfaces and controls. [tyre_shader.py](tyre_shader.py) binds the existing four tire meshes to `ksTyres` with a radial average for speed blur. Naming a diffuse material as a tire left four detection warnings. The native material cleared them in CSP and left the vertex and index buffers intact. This is a graphics effect.

### Audio decisions

The two onboards show a strong moving line near 34.9 Hz per m/s after aligning the GoPro GPS traces by 0.14 s and 0.22 s, respectively. The donor CAD shows 13 drive and 43 driven sprocket teeth. A 13th-order reference is consistent with the chain mesh. This was a pitch-mapping choice. It does not identify every acoustic source, establish the actual Benjamin tooth count or modify Benjamin’s reduction ratio.

[orders.py](orders.py) uses the speed prior to track the spectral line. [samples.py](samples.py) resamples the moving tones to fixed anchor frequencies, reduces wind and level changes, aligns overlaps and closes the loops. Five pitched layers use 960, 1,800, 3,600, 1,950 and 3,600 rpm anchors. Rolling and steady layers use smaller pitch changes. The seven mono PCM files use 48 kHz, 16 bit and total 1,742,324 bytes.

[orion_audio.lua](orion_audio.lua) reads the player’s motor RPM and torque signal, throttle, brake, road speed and camera state. A separate CSP Lua app places the sounds in the world, blends drive and coast and mutes paused or menu states. On this CSP installation a dashboard-hosted test played at constant speed when the app-hosted events followed their pitch commands. The app uses Car Components because the engine and transmission buses were silent in the no-bank test. Saved engine and transmission settings scale that mix. See the [CSP audio API](https://github.com/ac-custom-shaders-patch/acc-lua-sdk/blob/main/lib_audio.lua) and [recorded event trace](reports/ac_audio_events.csv).

[monitor.py](monitor.py) runs the Lua mixer offline. [probe.py](probe.py) adds timeline logging to a temporary test copy. [sound_check.py](sound_check.py) evaluates an actual stereo recording using a single alignment offset, 85 ms spectral windows and a ±164 Hz local search around the 13th order. The result uses overlapping windows above 650 rpm. It verifies synchronization within that search range. The [preview](media/Benjamin-in-AC.wav) is a trimmed, gain-adjusted recording of AC playback. The [installed checks](reports/installed.json) identify the graphics and metadata differences between the probe and the release and check that the seven files and mixer agree after removing the logging.

## Repeat the local driving checks

The following commands launch offline AC. Run them only while the game is closed. The test profile temporarily uses desktop output, a silent in-game master and zero force feedback. The script backs up the saved profile, verifies recovery and removes the test app after each run. It preserves the permanent Benjamin audio app. Use new run labels. Leave the lab track selected for any driving command.

```powershell
$env:BB_AC = 'C:\Program Files (x86)\Steam\steamapps\common\assettocorsa'
$env:BB_DOC = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Assetto Corsa'
$env:BB_WIDTH = '2560'
$env:BB_HEIGHT = '1440'
$env:BB_TRACK = 'lhre_benjamin27_lab'
& $python bench.py installed check-turn --profile --photo --drive
& $python bench.py installed check-straight --profile --sweep --motion
& $python install.py --check
```

The release-machine audit in [acceptance.py](acceptance.py) also requires the saved local session evidence, playback probe and clean rebuild. Run it immediately after the two drives with their labels and the clean `rebuild-…` folder name. A later game launch can change the files included in the profile check.

[run_benchmark.py](run_benchmark.py) runs or resumes the matched desktop matrix using the exact scratch builds `native02` and `compact02`. To reproduce them in a fresh scratch folder containing the finished geometry, mesh data and samples, use `python stage.py native02` and `python compact.py compact02`. [performance.py](performance.py) reads the recorded frames, checks the build and settings, and writes the [results](reports/performance.md). These tests compare whole car packages. They cannot isolate the cost of one shader or estimate headset latency.
