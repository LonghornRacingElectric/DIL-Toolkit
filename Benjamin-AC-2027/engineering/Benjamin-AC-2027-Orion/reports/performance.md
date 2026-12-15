> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Install-Benjamin-AC-2027-v1.0.0.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Benjamin in Assetto Corsa

**Keep the detailed car and start the headset test at 2× MSAA.** At 1440p the two Benjamin builds had similar frame times. At 4K both slowed down sharply as MSAA increased. Check the actual compositor timing before increasing resolution or antialiasing. The tests left the saved Oculus settings unchanged.

![Desktop frame time comparison](../media/frame-times.png)

## Cockpit results

Each mean gives the same weight to each run. The 99th percentile column gives the highest run value for that condition. The last column counts frame intervals longer than 1/90 second.

| Desktop resolution and MSAA | Build | Runs | Mean, ms | Worst p99, ms | Over 11.11 ms / frames |
|---|---|---:|---:|---:|---:|
| 1440p / 8× pits | Earlier build | 2 | 2.10 | 4.64 | 0 / 8586 |
| 1440p / 8× pits | New build | 2 | 2.12 | 4.66 | 0 / 8503 |
| 1440p / 8× driving | Earlier build | 2 | 1.72 | 4.52 | 0 / 13574 |
| 1440p / 8× driving | New build | 2 | 1.55 | 3.63 | 0 / 14760 |
| 4K / 2× pits | Earlier build | 2 | 6.45 | 13.13 | 83 / 3772 |
| 4K / 2× pits | New build | 2 | 4.27 | 8.18 | 1 / 4612 |
| 4K / 2× pits | Lighter trial | 2 | 5.57 | 8.38 | 2 / 3233 |
| 4K / 4× pits | Earlier build | 2 | 21.80 | 27.23 | 825 / 825 |
| 4K / 4× pits | New build | 2 | 29.30 | 40.08 | 628 / 628 |
| 4K / 4× pits | Lighter trial | 2 | 28.34 | 39.18 | 649 / 649 |
| 4K / 8× pits | Earlier build | 1 | 68.71 | 80.06 | 131 / 131 |
| 4K / 8× pits | New build | 1 | 70.30 | 78.21 | 128 / 128 |

## What the test covered

- The earlier car is the original Benjamin 2027 R20 package with its earlier body and dashboard audio. The new package uses the adapted Orion model and a dedicated CSP sound app. The lighter trial keeps the detailed steering wheel and dash with a 32,438-triangle near model. Both of the new variants use AC’s native tire shader.
- AC ran in 64-bit mode with CSP 0.2.11 build 3465. Single-car offline practice used the same car ID, skin and dynamics. The camera position changed to fit the new cockpit. This comparison includes both the visual and audio changes.
- The benchmark used the saved graphics quality settings with a windowed desktop camera, the test resolution and the stated MSAA. Vsync and the FPS cap were off. Mirrors were 512, shadows 2048, world detail 5 and postprocessing quality 3. See the [test profiles](settings/). The benchmark used a silent in-game master. The audio app remained active. Separate driving tests verified audible playback.
- Stationary runs captured 9 seconds per view after warmup. The open pad driving test used a straight acceleration to about 140 km/h, then lift, braking and stop. No steering corrections were commanded. At 1440p the starting order was new, earlier, earlier, new while driving and the reverse in the pits. At 4K and 2× the order was earlier, new, lighter, lighter, new, earlier. At 4× the order was new, lighter, earlier, earlier, lighter, new.
- The AC test app recorded update intervals and frame count. Elapsed wall time independently checks average FPS. These intervals include application and rendering time. They exclude headset transport, stereo rendering, tracking and compositor timing. A single car, an empty track and the fixed test weather limit how far the results transfer.
- The GPU was already using 9.0 to 9.2 GiB of its 11.9 GiB before these runs. The sampled GPU numbers are snapshots outside the timing windows. Memory pressure could explain part of the spread. They do not establish a specific bottleneck. With only one run per car at 4K and 8×, use that comparison as a stress check.
- At 4K and 4× the installed car averaged 29.30 ms against 21.80 ms for the earlier car. The reduced model saved about 0.96 ms per frame compared with the installed model. In the first new and reduced pair AC used about 403 MiB of shared GPU memory. In the second pair this fell to about 307 MiB and both ran faster. These are process samples taken shortly before timing. The small sample and changes in memory use limit conclusions about the cause of the gap.
- At 4K and 2× the installed car averaged 4.27 ms against 5.57 ms for the reduced version. The two installed runs ranged from 3.02 to 5.52 ms. That spread exceeds the difference between the means. The comparison supports keeping the more detailed cockpit and front suspension for now.

[Per-run results](timing_runs.csv) · [Grouped summary](timing_summary.csv) · [Frame CSVs (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) · [Tested hashes](benchmark_builds.json)
