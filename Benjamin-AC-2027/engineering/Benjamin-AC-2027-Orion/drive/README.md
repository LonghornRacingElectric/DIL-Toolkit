> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin at Magione

[Open the player (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) in a browser. Keep the files in `media/magione` together. The player needs no server or network connection. Choose **Cockpit**, **Chase** or **Both** at any point in the lap. **Highlights** and **Exterior** return to the grid if you switch to them after their last frame.

| Recording | Duration | Format |
|---|---:|---|
| [Highlights (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) | 51.03 s | 1080p60 |
| [Small copy (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) | 51.03 s | 720p30 |
| [Cockpit (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) | 100.52 s | 1440p60 |
| [Chase (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) | 100.52 s | 1440p60 |
| [Cockpit with chase inset (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) | 100.52 s | 1080p60 |
| [Nine exterior angles (Magione ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Magione-v1.0.0.zip) | 54.00 s | 1440p60 |

The three full videos start before launch and continue past the finish. The elapsed video time includes the grid start and runout. All six stills in the player are 2560 × 1440 frame grabs.

## What the recordings show

The installed [Benjamin 2027 car](../README.md) ran in offline solo practice on Magione in 64-bit Assetto Corsa with CSP 0.2.11 build 3465. The R20 hybrid uses 12 psi. The wings are visible but add no aerodynamic forces. The body uses team Orion CAD adapted to Benjamin. The sound app blends seven Orion onboard samples using the simulated driving state.

[The driver](line.py) takes a path from the live AC track spline and side distances. It smooths the path, plans a speed profile, then commands steering and pedals using preview and feedback. Its target limits were 138 km/h, 9.1 m/s² in corners, 6.2 m/s² on acceleration and 7.0 m/s² under braking. These are planning inputs. Actual speed reached 140.44 km/h. The game reported zero wheels outside the track on the three selected takes.

The driver and cameras run in a temporary test app with force feedback disabled. AC simulates the vehicle motion. Filming changed no forces, tires, setup calibration or installed car assets. Each practice restored the prior profile. These are desktop views with scripted driving. They cannot establish human handling, headset performance, real sound or accuracy at the limit.

## Timing and sound

The cockpit, chase and moving exterior shots are three separate practices aligned at launch. The [camera app](dashcam.lua) samples the AC framebuffer at 60 Hz through shared D3D11 textures. The [helper](capture.cpp) records 48 kHz stereo from the AC process tree. The test mix uses a reduced in-game master level. The published videos apply a constant gain per take and short start and end fades. The highlights also use 120 ms sound crossfades. The inset file uses the cockpit audio and instrumentation. Playback runs at the captured speed.

The [checks](../reports/magione/verification.json) cover every encoded frame, presentation times, audio, hashes and restoration. The [edit list](../reports/magione/edit.json) maps frames to the original recordings. Per-frame [cockpit](../reports/magione/cockpit.csv), [chase](../reports/magione/chase.csv), [exterior](../reports/magione/exterior.csv) and [highlight](../reports/magione/edit.csv) data feed the player at 15 Hz. The map follows the driven cockpit path. Section names use Magione’s installed section boundaries. Steering is handwheel angle.

The raw 60 Hz comparison has a single 17.6 cm cockpit-to-chase position difference at 10.55 s. One host row in each full take spans an AC update. The vehicle timestamp and position have advanced while the earlier control time remains. Comparing positions after excluding rows whose two clocks disagree by more than 0.05 ms from their median offset gives an 11.44 mm maximum. This check describes the logged trajectories at common simulation times. Frame sampling adds a few milliseconds of timing uncertainty. No video frames were removed or retimed to improve agreement.

## Record again

Use the Windows environment in [Reproduction](../Reproduction.md), the original adjacent Benjamin DIL tools, the installed release, Steam, the stock track, an NVIDIA NVENC encoder and a Visual Studio C++ toolchain with the Windows process loopback SDK. Close other AC sessions. The test expects the saved game audio master and engine controls to be audible. It leaves the Windows volume alone. These commands run from the project root in PowerShell. Use new take names and a copy of the project if retaining earlier exports. Publishing replaces the local output filenames.

```powershell
$env:BB_AC = 'C:\Program Files (x86)\Steam\steamapps\common\assettocorsa'
$env:BB_DOC = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Assetto Corsa'
$env:BH_SHOTS = Join-Path (Resolve-Path ..).Path 'tmp\orion-ac-20261215\movie'
$env:BB_WIDTH = '2560'
$env:BB_HEIGHT = '1440'
$env:OR_MSAA = '8'
$env:BH_RATE = '60'
python install.py --check
.\drive\compile.ps1 -Target (Join-Path $env:BH_SHOTS 'build')
$flags = @('--record','--sound','--log','12','--fps','180','--sun','-33','--top','138','--lat','9.1','--long','6.2')
python drive\take.py gridA --view cockpit --seconds 121 --lap @flags
python drive\take.py gridB --view follow --seconds 121 --lap @flags
python drive\take.py gridC --view angles --seconds 53.6 @flags
python drive\timeline.py gridA gridB gridC
python drive\publish.py gridA gridB gridC
python drive\photos.py gridA gridB gridC
python drive\cut.py gridA gridB gridC
python drive\both.py
python drive\preview.py
python drive\gallery.py
python drive\verify.py
python install.py --check
```

The December 15 recordings used `cockpit01`, `chase02` and `angles01`. The 180 Hz setting caps rendering. The video samples at 60 Hz. The three verified 1440p MP4s are the retained masters. The large temporary MKVs and duplicate muxes were removed. The local take folders retain the timestamps, original AC audio and logs. With those folders, [timeline.py](timeline.py) can reopen a verified master and map the trimmed frames to the original IDs. A new encode can differ from the original. The playback folder works on its own.
