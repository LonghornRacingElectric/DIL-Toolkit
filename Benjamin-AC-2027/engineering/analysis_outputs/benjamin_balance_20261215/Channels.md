> **Historical engineering record.** These runs used the earlier selectable setup. For the current two-car installation, use the [versioned player guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.1/Install-Benjamin-AC-2027-v1.0.1.md). In the old notation, 0/1/0 means ON and 0/0/0 means OFF. The [engineering ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) retains the complete run folders.

# Telemetry guide

All numeric files use CSV with one header row, a decimal point and SI units unless the header specifies degrees, millimeters, rpm, percentages or g. Missing values denote an absent event, an unmeasured variable or an inapplicable comparison. Read the status and cutoff fields before interpreting a blank.

## Time histories

Each [telemetry file (engineering ZIP)](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-Engineering-v1.0.0.zip) represents one independent paired input. `time_s` starts at driver handoff after the rolling entry. `scored` is 1 on the uninterrupted paired comparison and 0 on the retained tail. Time advances by 0.006 s. The files stop at the last common output time. A shorter BobSim run can leave additional AC samples in the original record. The exit chart follows each car to its own cutoff.

The `bob_` and `ac_` prefixes identify the model. The coordinate convention is X forward, Y left and Z up. Positive steering, yaw and lateral acceleration mean left. The exit charts multiply yaw and lateral acceleration by turn sign and display outward slip as `−sign(turn) × β`. The raw traces retain signed values.

| Column after prefix | Meaning |
|---|---|
| `hand_deg` | Requested handwheel angle in degrees. Positive left. This is before the AC rack correction. |
| `gas`, `brake` | Direct driver demand from 0 to 1. |
| `speed_mps`, `acc_g`, `lat_g` | Speed magnitude and body-axis inertial longitudinal and lateral acceleration in g. The separate steady table uses `V r / g₀`. |
| `yaw_rps`, `yaw_dps` | Yaw rate in radians per second and degrees per second. Here rps means radians per second. |
| `beta_deg` | Body sideslip in degrees from body lateral and longitudinal velocity. Very large angles after spin are outside the scored range. The steady solver uses horizontal travel direction relative to heading. |
| `roll_deg`, `pitch_deg` | Signed body rotations. A positive roll lifts the left side and positive pitch tips the nose down under the adopted axes. |
| `s_m`, `y_m` | Forward and left position in the initial frame, in meters. The forward coordinate can decrease in a long turn. It is not arc length. |
| `heading_rad` | Unwrapped heading relative to the initial heading. |
| `rpm`, `torque_Nm` | Motor rotational speed and drive torque after the 3.31 reduction, before the differential split. |
| `front_angle_deg` | Mean heading at the front minus mean heading at the rear. |
| `geom_deg`, `excess_deg` | Small-angle steering reference and handwheel divided by the nominal ratio minus that reference. In transients, yaw rate and path curvature need not agree. |
| `front_Fz_N`, `rear_Fz_N`, `total_Fz_N` | Sum of contact normal loads on each axle and all four tires. |
| `balance_pct` | Front fraction of the normal load, as percent. This is a load statistic. |
| `front_Fy_N`, `rear_Fy_N` | Axle lateral force in body axes, with wheel headings applied to both tire force components. |
| `front_alpha_deg`, `rear_alpha_deg`, `front_minus_rear_deg` | Normal-load-weighted axle slip angles and their difference. |
| `min_load_N`, `max_load_N`, `max_abs_alpha_deg`, `peak_rear_kappa` | Instantaneous extrema across the wheels, with the last field using the larger signed rear slip ratio. |
| `out_Fz_N`, `out_alpha_deg`, `out_kappa`, `out_ia_deg` | Count of tires outside the fit in that coordinate. `out_slip` is 1 if angle or longitudinal slip is outside the range. |
| `ac_rack_demand_deg`, `ac_ffb` | Additional AC instrument channels for steering demand and the FFB signal. The latter has no direct BobSim comparator. No wheel force was played to the driver. |
| `ac_minus_bob_along_m`, `ac_minus_bob_left_m` | Position difference at the same instant, resolved in the horizontal frame of BobSim's heading. |

For each corner, append `FL_`, `FR_`, `RL_` or `RR_` after the model prefix. For example, `bob_RL_kappa` is the BobSim rear-left longitudinal slip ratio.

| Wheel signal | Meaning |
|---|---|
| `Fz_N` | Contact normal load in newtons. |
| `Fx_N`, `Fy_N` | Tire-coordinate forces in newtons, positive forward and left. |
| `Mz_Nm` | R20 aligning moment in N·m. AC supplies the scripted target. |
| `alpha_deg` | Slip angle used for tire evaluation. Transients include relaxation. |
| `kappa` | Longitudinal slip ratio, positive in drive and negative under braking. Multiply by 100 for percent. |
| `camber_deg` | Road-relative camber in the common signed wheel-axis convention. The base evaluator takes its negative as signed inclination. |
| `heading_deg` | Wheel heading relative to the body, in degrees. |
| `omega` | Wheel angular velocity in rad/s. |
| `jounce_mm` | Jounce relative to the reference station, in millimeters. Positive is compression. |

## Result tables

| Question | Start with |
|---|---|
| Where is the peak and how wide is it? | [Peaks](results/limits.csv), [matched steering](results/steady.csv), [BobSim 1° sweep](results/dense_bob.csv) |
| How does steering demand increase? | [Same g](results/gradients.csv), [same fraction of peak](results/relative_comparison.csv), [matched radius](results/circle_hand.csv), [confirmed circles](results/circles.csv) |
| Which axle runs out of force? | [Peak reserve](results/limit_reserve.csv), [all stations](results/steady_reserve.csv), [timed force diagnostics](results/power_states_reserve.csv) |
| How similar are the traces? | [Maneuver RMS](results/errors.csv), [channel errors](results/errors_by_channel.csv), [timing](results/timing.csv), [synchronization](results/synchronization.csv) |
| When does the rear rotate? | [Signed warning events](results/events.csv), [brackets](results/thresholds.csv), [rear-led diagnostic](results/rotation.csv), [same-time conditions](results/at_bob_rotation.csv), [rotation delay](results/rotation_pairs.csv), [tire yaw impulse](results/yaw_moments.csv) |
| What happens when the driver changes pedals? | [Lift and corner braking](results/actions.csv), [long pickup](results/long_events.csv), [power then lift](results/power_lift.csv) |
| Which assumptions matter? | [Fit coverage](results/tire_domain.csv), [mirror and calibration checks](results/control_peaks.csv), [correlation on/off](results/control_inputs.csv), [vertical projection](results/projection_peaks.csv) |
| Are the results repeatable? | [AC repeats](results/repeats.csv), [BobSim integrator](results/integrator.csv), [rack grid](results/rack_grid.csv), [audit](results/audit.json) |

`side` equals +1 left and −1 right. `h` is signed handwheel angle in degrees and `v` is target speed in m/s. The event columns `t5_s` and `primary_s` are times on the test clock. `dt5_s` and `elapsed_s` start at the maneuver's pedal change. `hit5` means the body-slip criterion was met. `hit` in the rotation table means the separate rear-led criterion was met. `censored_no5` means there was no 5° event before an early cutoff. A `confirmed` snapshot is taken 42 ms after the start of the qualifying BobSim interval, at the same time in both models.

In the repeat and integrator tables, `base5` and `check5` are 1 after an observed 5° crossing and 0 after a completed power-on window without one. An empty cell indicates a cutoff before a crossing or a maneuver without this test. `same_5deg_result` compares only two classifiable outcomes.

## Example

```python
import pandas as pd

d = pd.read_csv("telemetry/drive36_L.csv")
q = d[d.scored == 1]
print(
    q.loc[
        q.time_s.eq(2.886),
        [
            "bob_yaw_dps",
            "ac_yaw_dps",
            "bob_beta_deg",
            "ac_beta_deg",
            "bob_RL_kappa",
            "ac_RL_kappa",
            "bob_rear_Fz_N",
            "ac_rear_Fz_N",
        ],
    ]
)
```
