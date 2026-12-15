# Two-car acceptance · v1.0.0

Both installed cars completed a dry, offline practice session on the LHRe Benjamin Dynamics Pad in 64-bit Assetto Corsa with CSP 0.2.11 build 3465. The test selected D, accelerated, steered in both directions, lifted and braked. The test app supplied driver inputs only during these sessions. It read back the car's live CSP controller channels. It never modified the delivered physics scripts.

| Observed channel | [ON trace](ON/drive.csv) | [OFF trace](OFF/drive.csv) |
|---|---:|---:|
| Recorded samples | 280 | 280 |
| Correlation flag for entire run | 1 | 0 |
| Practice pedals / mirrored right tire | 0 / 0 | 0 / 0 |
| Peak speed | 37.709 km/h | 38.348 km/h |
| Peak absolute steering | 19.222° | 19.195° |
| Peak road-plane correction | 32.1183 N | 0 N |
| Peak inertia correction | 61.4262 N·m | 0 N·m |
| Speed at end | 0.093 km/h | 0.021 km/h |

| [ON result](ON/result.json) | [OFF result](OFF/result.json) |
|---|---|
| ![Cockpit with CORR ON visible](ON/cockpit.png) | ![Cockpit with CORR OFF visible](OFF/cockpit.png) |

Both sessions loaded the R20 Hybrid 12 psi and reported all seven Orion samples playing. The game master was muted during the tests. The check verifies sample activation. It does not assess loudness, actual wheel effort or VR. AC also logged generic device warnings during the temporary keyboard test with force feedback disabled. Neither session produced a Lua script error. The test restored all 29 tracked profile and log entries, removed the temporary app and verified every installed file against the 119-file manifest.

The purpose is to verify the selected mode, controls, powertrain, display and asset loading. Small differences in driver input timing between sessions make these short runs unsuitable for scoring handling. For the matched comparisons, use the [maneuver dataset](../correlation/README.md).

## Channel definitions

`sim_ms` is AC session time. `kmh`, `rpm`, `gear`, `gas`, `brake`, `steer_deg` and `motor_Nm` are observed vehicle signals. `steer_in` is the input before lead, normalized to full travel. `practice`, `match` and `pair` are the reduced pedal, correlation and right-side mirroring flags. `live = 27` confirms that the custom physics callback ran. `frame_N` and `torque_Nm` are the magnitudes of the added road-plane force and body inertia correction. The traces do not include the separate normal-force channel.

[Maintainer test](../tests/drive_pair.py) · [Build and verification](../BUILD.md)
