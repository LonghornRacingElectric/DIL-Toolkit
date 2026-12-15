> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin at Michigan AutoX

[Open the player (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) · [Full lap with cockpit, chase and data](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-both.mp4) · [39-second highlights](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-limit.mp4) · [Gentle and hard pickup](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-exit.mp4) · [Six throttle inputs](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-sweep.mp4)

[Benjamin under power at the tight right, with a three-second trace of both rear tires (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip)

The scripted driver ran the installed Benjamin 2027 car in Assetto Corsa solo practice on December 15, 2026. The cockpit run took **74.855 s** between the start and finish gates. It reached **129.9 km/h** and **1.31 g lateral**. It spent 18.22 s above 1 g lateral, including 7.79 s with more than 19% throttle and 0.16 g forward acceleration. These are measurements of this DIL configuration. No real-car handling or competition time was inferred.

## What to watch

Use the elapsed time on the video bar. The timer within the video starts at the first timing gate, 4.11 s into playback.

| Video time | What happens in the cockpit run |
|---|---|
| 0:06 | The driver feeds in power through the first right as the steering unwinds. The separate power test uses this same corner and a different approach. |
| 0:10.31 | The front axle reaches 9.4° of load-weighted slip angle. The rear is near 1.9°. The front tires scrub through the tight left. |
| 0:41.95 | In the slow right, the inside right rear reaches 39.9% longitudinal slip. The left rear is at 1.1%. The high yaw rate here also reflects the short turn radius. One spinning tire alone does not establish power oversteer. |
| 1:05.91 | As the driver unwinds the wheel at about 87 km/h, the car carries 1.05 g lateral with 36% throttle. The velocity vector points 2.8° left of the nose in the right turn. |
| 1:09.73 | Peak lateral acceleration reaches 1.31 g in the direction change. The rear axle peaks at 4.88° of load-weighted slip angle about a second later. |
| 1:18.96 | The car crosses the finish at about 130 km/h. |

The running time includes 0.8 s on the grid, a standing launch, the rolling timing gates and about 0.47 s of runout. The driver crossed the first gate at 76.6 km/h. The reference line between gates measures about 1,124 m. Timing comes from interpolating the horizontal vehicle position across the installed gate lines. The recorded laps passed both intermediate gates. AC reported no wheels out and no collision depth in the selected passes. A plan-view clearance check flagged no cones. The smallest estimated margin was 54 mm for the cockpit pass. This screen uses a 1.642 × 2.89 m rectangular envelope around the car and a conservative radius for each track object. Cone positions, envelope assumptions and time sampling limit its accuracy. These are unofficial times.

## Power on corner exit

The [comparison](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-exit.mp4) opens with a chase run at real speed. It then shows two additional runs at quarter speed with held frames, followed by real-time playback. The [six-run film](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-sweep.mp4) adds four intermediate throttle caps. All six use a camera that follows the car's position and keeps its heading fixed in world space. The sound plays only in the real-time sections. Normal-speed comparisons use the sound of the hardest run.

All six enter the test at **38.1 km/h**. The script repeats the original steering and brake demands from 5.39 through 5.71 s after launch. The driver follows the same throttle ramp with the indicated ceiling. The last run leaves the original ramp uncapped. It reaches 55.6% during the interval. The entry speed spread was 0.008 km/h. Measured handwheel angles stayed within 0.84° across all six runs and within 0.57° for the gentle and hardest pair. Each driver resumes independent control after 0.32 s.

**Measurements at +0.26 s** come from the [100 Hz data](../reports/michigan/sweep-series.csv). The handwheel is still 15–16° right.

| Actual throttle | Yaw right | Body sideslip left | Right rear slip | Left rear slip | Rear slip angle |
|---:|---:|---:|---:|---:|---:|
| 18% | 52.7°/s | 0.15° | 10.8% | 0.8% | 3.85° |
| 30% | 83.7°/s | 3.30° | 21.3% | 2.7% | 7.46° |
| 36% | 95.7°/s | 4.56° | 26.4% | 3.9% | 8.87° |
| 42% | 105.2°/s | 5.51° | 31.7% | 5.3% | 9.90° |
| 48% | 111.9°/s | 6.01° | 36.8% | 8.5% | 10.38° |
| 53.9% | 113.5°/s | 6.08° | 39.6% | 10.9% | 10.44° |

**The extra rotation begins before the rear tires leave the fitted slip range.** At 30%, the car carries more rear slip angle and develops much more yaw than at 18%. The right rear is spinning faster than the left as both rear tires provide drive and cornering force. At 36% the inside rear passes the positive slip boundary. That boundary describes the fit. It does not define a universal breakaway throttle. The 30% case reaches 5.79° of outward sideslip and comes back toward alignment. The hardest case reaches 26.28° about 0.60 s after the split. Those peaks include independent steering, lift and throttle corrections. The large slide occurred only in the separate test.

- The fitted R20 ranges are 197–1,207 N vertical load, −35% to +25% longitudinal slip and ±12.25° slip angle. The inside front dropped below 197 N in **all six** comparisons. On the hard pickup, right rear slip exceeds +25% at +0.172 s. An individual tire passes 12.25° at +0.266 s. The existing physics code blends toward a sliding-force direction beyond the fit. The 26° slide has substantial uncertainty.
- On the timed run, at least one wheel was outside the fitted load range for 19.64 s. A front tire passed −35% slip for 7.25 s in total. The inside front wheel nearly stopped for a combined 5.05 s with vehicle speed above 6 m/s and absolute wheel speed at most 0.5 rad/s. The native AC channel gives 4.80 s by the same test. The outside front never met that condition. Rear drive slip passed +25% for 1.04 s, always on just one wheel.
- This study compares driver inputs in one DIL. It does not isolate the differential, establish a physical traction limit or resolve AC versus BobSim accuracy.

[Matched pair summary](../reports/michigan/pickup.json) · [Six-run table](../reports/michigan/sweep-summary.csv) · [Timing and controls](../reports/michigan/sweep.json) · [Held frame at +0.26 s (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) · [After the lift (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip)

## Vehicle, driver and course

The car is [Benjamin 2027](../README.md), with Fv43/Rv60 suspension, the R20 hybrid at 12 psi, and the existing motor and differential. The shell, wing and sampled sound come from Orion, the team’s other car. No aerodynamic forces act on the car. The installed physics and calibration remained unchanged. The normal DRIVER profile uses direct pedals, the existing BobSim correlation terms and no right-tire mirroring. The [calibration record](../../Benjamin-AC-2027/docs/Calibration.md) describes the steering, inertia and force adjustments already in the DIL. All filming used AC with CSP 0.2.11 build 3465. ABS, traction control, stability assistance, damage and wear were off.

The installed course is the [FSAE Michigan AutoX ’18 beta](https://www.overtake.gg/downloads/fsae-michigan-autox-18-beta.21013/). The author describes a preliminary layout. The local UI fields are placeholders. The course file matches the KN5 in the existing May 7, 2018 archive. The project includes no track assets. The track was already installed. Its AI folder was empty.

| Local item | SHA-256 |
|---|---|
| `fsae_michigan18.zip` | `708008f13d3a58d08323ded9139d483cbf15fc885d493027f5f41193d41d5241` |
| `fsae_michigan18.kn5` | `2cf0d2156b245a9d8d238fb4802f8cde68a1582c10e7be9c85cf9e147f366530` |
| Installed car `data/script.lua` | `1ba44b66144fdbb426b2ed122bdfa3d17cbffe338526e475aed68567fd3e772d` |

[The path planner](path_ax.py) reads the existing white lines, cones and timing gates. It smooths the driver’s path within the available space. [The driver](control.py) plans speed from curvature and an acceleration budget, then steers and moves the pedals from heading, position, velocity and yaw feedback. For the full lap it also backs out of the throttle and countersteers as estimated rear slip grows. The power test uses the earlier, less restrained pickup and the replayed interval described above. The script has fast feedback and exact state information. A human may react differently. The test adds no physics forces and uses no wheel-slip feedback to regulate the pedals.

## Watch and inspect

| Video | Duration | Resolution and rate |
|---|---:|---|
| [Cockpit (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) · [Chase (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) · [18 exterior shots (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) | 79.43 s each | 1440p60 |
| [Both cameras and data](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-both.mp4) · [Smaller copy (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) | 79.43 s | 1080p60 · 720p30 |
| [At the limit](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-limit.mp4) · [Smaller copy (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) | 39.33 s | 1080p60 · 720p30 |
| [Power test](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-exit.mp4) · [Smaller copy (Michigan ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Michigan-v1.0.0.zip) | 25.45 s | 1080p60 · 720p30 |
| [Throttle sweep](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-sweep.mp4) | 18.47 s | 1080p60 |

Keep the files in `media/michigan` together for local playback. Switch from Highlights to a full camera to inspect the same moment. The player uses 60 Hz records. It follows the 30 Hz instrument updates in the two videos with dashboard overlays, including extra updates at cuts and at the right rear peak. The full-run videos are **three separate drives** synchronized at launch. The maximum aligned separation from the cockpit pass was 3.54 cm for the chase and 3.14 cm for the exterior. The times span 1.5 ms. The cockpit supplies the sound and telemetry in the combined video and the highlights. The clean angles each have their own sound from the game process. The edit uses a fixed gain per take and short fades. The highlight clock gives the original video position. Its acceleration plot points forward for drive and toward the inside of the corner for lateral acceleration.

[Full-run summary](../reports/michigan/full-runs.json) · [Cockpit CSV](../reports/michigan/cockpit.csv) · [Chase CSV](../reports/michigan/chase.csv) · [Exterior CSV](../reports/michigan/exterior.csv) · [Original control and timing logs (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Camera edit list](../reports/michigan/limit-timeline.csv) · [Video and setup checks](../reports/michigan/verification.json) · [Playback tests](../reports/michigan/playback.json)

The per-video CSVs use seconds from the first video frame and seconds from launch. Steering is handwheel angle. Steering, yaw rate and lateral acceleration are positive right. Body sideslip is positive left. The player labels the direction explicitly. Longitudinal slip is positive under drive. Axle slip angles are vertical-load-weighted means of the absolute tire angles. The [observer](observe.lua) samples the custom R20 angles, slip ratios and wheel speeds together with chassis motion and loads. [The analysis](audit.py) differentiates horizontal world velocity with a Gaussian filter of 35 ms standard deviation and resolves the result along the instantaneous body axes. The game clock supplies timing. The archive preserves host samples with timestamps, input settings and capture tick logs. It contains no game assets.

## Reproduce locally

The [capture prerequisites](../drive/README.md) apply. Use Windows, Python 3.12 with the [project dependencies](../requirements.txt), the adjacent Benjamin-AC-2027 project, the installed release and the existing Michigan course. The recorder requires Windows process audio loopback, Visual Studio C++ tools and NVENC. The optional browser check uses Playwright with Chrome. Close other AC sessions before the test. Run the following in PowerShell from the project root. Use a fresh temporary path and a separate copy of the project to preserve current exports. The scripts refuse to reuse take directories. They write fixed output filenames.

```powershell
$env:BB_AC = 'C:\Program Files (x86)\Steam\steamapps\common\assettocorsa'
$env:BB_DOC = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Assetto Corsa'
$env:AM_TMP = Join-Path (Resolve-Path ..).Path 'tmp\michigan-retest'
$env:BH_SHOTS = $env:AM_TMP
$env:BB_WIDTH = '2560'
$env:BB_HEIGHT = '1440'
$env:OR_MSAA = '8'
$env:BH_RATE = '60'
python install.py --check
.\drive\compile.ps1 -Target (Join-Path $env:AM_TMP 'build')
$flags = @('--record','--sound','--fps','180','--lat','11.95','--long','8.45','--slow','7.45','--gap','1.315','--top','130','--look','.975','--lead','.051','--advance','.076','--drive','1.055','--log','12')
python autox\run.py cab07 --view cockpit @flags
python autox\run.py tail07b --view follow @flags
python autox\run.py beauty07 --view angles @flags
$entry = @('--record','--sound','--fps','180','--lat','10.45','--long','7.4','--slow','7.15','--gap','1.33','--top','121','--lead','.06','--advance','.084','--look','.88')
python autox\run.py break01 --view follow --seconds 12 @entry
$paired = @('--match','break01','--view','sky','--split','5.39','--release','5.71','--seconds','6.34')
python autox\run.py lowSky01 --cap .18 @entry @paired
python autox\run.py highSky01 --cap 1 @entry @paired
foreach ($level in 30,36,42,48) {
    python autox\run.py "step$level" --cap ".$level" @entry @paired
}
python autox\exit_review.py --encode
python autox\sweep.py --encode
python autox\render.py cab07 tail07b beauty07 --masters --duo --ab
python autox\photos.py
python autox\limit.py --encode
python autox\compact.py
python autox\gallery.py
python autox\check_ax.py
python autox\archive_ax.py
python autox\playback.py
python install.py --check
```

The original local take root was `tmp/orion-ac-20261215/michigan` in the workspace. The 180 Hz cap applies to game rendering. The recorder saves 60 Hz. The six short overhead passes end at the requested 6.34 s and have the run status `timeout`. The initial chase pass ends on the controller’s deviation guard after the excerpt. Only the three full passes are lap results. The helper restores the game profile and verifies the car, sound app and installed track after each run. The selected videos use contiguous saved ticks. The full-length 1440p MP4s are the retained masters. The staging area keeps the timing tables, game audio, short power captures and trim records. The three full-run source MKVs and duplicate video exports were removed after verification. [The reader](footage.py) verifies the MP4 hashes and can reopen the trimmed recordings. A future run can vary with frame timing. Recheck the measured values before reusing the captions.
