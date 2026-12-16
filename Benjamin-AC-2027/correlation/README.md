# What the earlier matched runs show

> These results predate the v1.1.0 steering, mirrored setup, pedal, road-load and correction changes. [Read the current tests](../validation/v1.1.0/README.md).

The benchmark is the reduced 2027 BobSim model with the coupled R20, driveline and transient slip. The original two entries preserved the old direct-pedal setups. ON maps to **0 / 1 / 0** and OFF maps to **0 / 0 / 0** in the historical reports. The values mean Pedals, BobSim correlation and Mirror right R20.

## Steering response

The [paired CSV](data/correlation.csv) covers 15 common inputs, including calibration runs. Turning correlation on lowered yaw-rate RMS error in 15 tests and wheel-load RMS error in five. The median paired changes were −0.489°/s and +0.586 N. These numbers describe agreement between simulations.

![Slalom yaw and load response](01-Slalom.png)

## Steady limit

Both models show understeer as the available front grip runs out in the studied steady turns. At 16 m/s the left-turn peak was 1.271 g in BobSim and 1.288 g in AC. Right-turn peaks were 1.207 g and 1.228 g. The signed tire fit produces a left/right difference. The physical mounting convention remains open.

![Steady tests in both directions](02-Steady-turns.png)

## Power on exit

In a fixed-steering test, AC carried more rear load under throttle. The inside rear developed less drive slip, the differential transferred less torque to the outer wheel, and yaw built later. With equal inputs the two differential laws agreed. A separate [force-balance audit](../engineering/analysis_outputs/benjamin_vertical_balance_20261215/README.md) found mean absolute total load errors of 0.14 N in AC and 59.37 N in reduced BobSim across 144 steady turns. That check favors AC for the total load. It cannot establish which individual wheel load or real spin threshold is correct.

![Fixed-steering throttle pickup](03-Power-exit.png)

The inside front fell below the fitted 197 N load boundary in this example. Large slides also exceed the tire's drive-slip range. The Michigan throttle clips demonstrate the response in AC. They are separate from these matched runs. No differential or grip change was made to hide the discrepancy.

[Power diagnosis](../engineering/analysis_outputs/benjamin_power_cause_20261215/README.md) · [Methods](../engineering/analysis_outputs/benjamin_balance_20261215/Methods.md) · [Correction terms](../engineering/analysis_outputs/benjamin_ac_overview_20261215/README.md)

## Replot

Use Python 3.12, NumPy, pandas, Matplotlib, Pillow and Segoe UI. Run `python figures.py` from this folder. The script checks the [input hashes](figure-inputs.json) and reads only the packaged CSV and NPZ files. The original Windows environment reproduced all three PNGs byte for byte. Different fonts or plotting libraries can change pixels.
