# 2027 engineering record

**[Current two-car installation](../downloads/Install-Benjamin-AC-2027-v1.1.0.md)** · [Full engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip)

These folders contain the development inputs, source, methods and summary results. The earlier studies used a single car with a selectable correction switch. Use the original tag for the earlier standard setup and OFF comparison. The [v1.1.0 calibration](../validation/v1.1.0/README.md) changes the chassis corrections, steering feedback, default tire orientation, pedal maps and road load. The release [pair builder](../tools/pair.py) makes those choices permanent per car. The post-build [driving checks](../validation/README.md) refer to the two final entries.

| Investigate | Start with |
|---|---|
| What changed relative to the physical assumptions | [Calibration and departures](Benjamin-AC-2027/docs/Calibration.md), [vehicle](Benjamin-AC-2027/inputs/vehicle.json), [calibration values](Benjamin-AC-2027/src/calibration.json) |
| Which physics runs where | [AC and Lua division of work](analysis_outputs/benjamin_ac_overview_20261215/README.md), [vehicle Lua](Benjamin-AC-2027/src/vehicle.lua), [R20 Lua](Benjamin-AC-2027/src/r20.lua) |
| Original feasibility study | [Model comparison methods](analysis_outputs/benjamin_ac_feasibility_20261214/METHODS.md) |
| Cornering, braking, slalom and throttle tests | [Limit handling](analysis_outputs/benjamin_balance_20261215/README.md), [channels](analysis_outputs/benjamin_balance_20261215/Channels.md), [results](analysis_outputs/benjamin_balance_20261215/results/) |
| Rotation and the differential | [Power oversteer study](analysis_outputs/benjamin_power_cause_20261215/README.md), [per-run results](analysis_outputs/benjamin_power_cause_20261215/results/) |
| Which vertical loads to trust | [Force balance](analysis_outputs/benjamin_vertical_balance_20261215/README.md), [audit](analysis_outputs/benjamin_vertical_balance_20261215/results/audit.json) |
| Body, sound and desktop frame times | [Orion asset work](Benjamin-AC-2027-Orion/README.md), [source geometry hashes](Benjamin-AC-2027-Orion/reports/geometry_sources.json), [audio extraction](Benjamin-AC-2027-Orion/reports/sample_sources.json), [timing](Benjamin-AC-2027-Orion/reports/performance.md) |
| Scripted driver and recording | [Michigan](Benjamin-AC-2027-Orion/autox/README.md), [Magione](Benjamin-AC-2027-Orion/drive/README.md), [Michigan verification](Benjamin-AC-2027-Orion/reports/michigan/verification.json) |

The Git subset omits large raw simulation traces, generated report viewers, previous installer modules and duplicate builds. The engineering ZIP keeps the original development layout for reproducing historical analysis. Extract it separately. Its old single-car drivers and test harnesses can conflict with the current ON entry. Run historical checks in an isolated copy. Reproducing the BobSim solves requires the separate team Docker environment and source inputs. Reproducing the Orion asset conversion requires the team's original geometry and recordings. The two-car driver build has none of those dependencies.
