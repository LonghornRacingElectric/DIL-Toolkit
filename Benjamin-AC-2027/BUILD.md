# Maintain the two-car package

The 2027 release is independent of the Nightwatch version in the parent repository. Run all commands from `Benjamin-AC-2027`. The normal [driver installation](downloads/Install-Benjamin-AC-2027-v1.1.0.md) does not require a checkout.

## Rebuild the player ZIP

Use Git and Python 3.10 or newer. Check out the desired tag before rebuilding. Commit any intended edits before running the builder. It reads the pinned Git blobs for `runtime/`, `runtime.sha256`, `VERSION` and the installer, wheel check and guide templates. Local Steam content, previous DIL releases, the engineering archive and network services are unnecessary.

```powershell
python tools/build.py
python tools/build.py --verify
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-install.ps1 -Zip dist/Benjamin-AC-2027-v1.1.0.zip
```

The first command writes the player ZIP, guide and checksums to `dist/`. The second checks rebuilt bytes against the three corresponding Git blobs in `downloads/`. The archive uses sorted entries, fixed timestamps and modes, and stored data. The external guide pins the ZIP hash. Both guides pin the installer and wheel-check hashes. The read-only wheel check stays outside the AC payload. The installer pins the manifest digest and checks every payload file.

## Release layout

- `runtime/` holds the 65 single-car source files with updated display metadata plus AC's own 279-byte model node list. Preserve CRLF in `proview_nodes.ini`. AC otherwise adds the table on first load. The [source inventory](runtime.sha256) protects the exact input bytes.
- `tools/pair.py` derives two independent 55-file cars. It fixes the correlation flag, removes the old setup selector, renumbers the remaining switch and names the three LODs for each car. It uses live physics channels to distinguish ON, OFF and missing physics. The audio app accepts exactly the two player IDs.
- Only the correlation Boolean differs between the two delivered physics scripts. The vehicle display names, LOD references and UI descriptions also differ. The builder checks all remaining file contents across cars, including every mesh, torque and tire lookup table, sample and setup file. The CSP dashboard animates the pilot instead of AC's default driver.
- The nine-file dynamics pad and two-file audio app are shared. The 121 files live under `assettocorsa/` inside the ZIP. The installer owns only the four roots listed in the guide. All controller, telemetry and scripted-driver test code stays outside that payload.

When the model changes, update the shared input once. Inspect its diff and runtime references before refreshing `runtime.sha256`. Revalidate the R20 curve references, road factor, calibration notes and any changed test expectations. Keep the ON and OFF difference restricted to the correlation flag.

## Acceptance tests

The [PowerShell suite](tests/test-install.ps1) creates a disposable test game tree with a CSP metadata fixture. It checks missing prerequisites, read-only preflight, a clean install, idempotence, independent hashes, a modified old car, restore, failed-install rollback, changed files and a damaged backup. It preserves an unrelated car. Close AC before running the test. The installer checks for open sessions even on the fixture. The fixture never starts the game.

A separate [driving test](tests/drive_pair.py) needs an idle Windows rig, Steam running, the extracted verified ZIP, both cars installed and the standard Documents profile initialized. Use Python 3.12 with NumPy and pywin32 from [the development requirements](engineering/Benjamin-AC-2027/requirements.txt). Set `BB_AC` to the game root, `BB_DOC` to the active Assetto Corsa document directory and pass a new local scratch folder. The test restores saved settings and logs, removes the temporary controller and keeps test evidence in scratch. Never publish the scratch folder. It contains private profile backups.

```powershell
python tests/drive_pair.py --manifest "$extracted\manifest.json" --scratch "$newScratch"
```

Preserve only the cockpit image, CSV and result JSON from each mode in `validation/`. Check the logs, displayed mode and file verification before releasing. Confirm that the retired frame force stays zero in both modes. Only ON applies the inertia cross terms. Confirm channel 21 reports the mirrored default in both cars. The [v1.0.1 run record](validation/README.md) explains the limits.

## Wheel and road-load checks

Run `python tests/test_car.py dist/Benjamin-AC-2027-v1.1.0.zip` with the LuaJIT module from lupa. This checks the actual packaged scripts with a simulated CSP interface. The test verifies forward and reverse rolling moments, no drag at rest or in the air, mirrored signs, brake scaling, launch wake, torque limiting, throttle mapping and the net force and moment of the steering couple.

The [v1.1.0 driving record](validation/v1.1.0/README.md) separates those checks from live AC and virtual-wheel measurements. It also describes the torque projection and the before/after turn tests. No fixture controls a physical wheel. Run `python validation/v1.1.0/verify.py` to check the committed measurements and ZIP without launching the game. The optional figure script also requires Matplotlib.

## Versioning and supplemental files

Use semantic versions in this folder's `VERSION`. Bump major for incompatible installation or identity changes, minor for compatible calibration or feature updates and patch for compatible fixes. Use an annotated tag in the form `benjamin-ac-vX.Y.Z` and record the SHA-256 of the tested driver ZIP in the tag. Do not move published tags. Keep the parent car and its `vX.Y.Z` workflow independent.

For a new release, build the committed candidate, test on Windows and copy the generated trio from `dist/` into `downloads/`. Refresh the guide links and verification record. Commit the final downloads and check `python tools/build.py --verify` on that commit. For authorized publication, use GitHub release assets with the separate 2027 release tag and keep the parent release marked latest.

The [v1.1.0 release](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/tag/benjamin-ac-v1.1.0) contains the driver ZIP, guide and [checksums](downloads/SHA256SUMS.txt). The [digest history](downloads/RELEASE-SHA256SUMS.txt) also covers the earlier public files. The historical engineering archive and recordings remain on the [original release](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/tag/benjamin-ac-v1.0.0). To recreate those archives on the original study workstation, use the v1.0.0 tag and Python 3.12.

```powershell
python tools/pack_evidence.py "$studyWorkspace" "$output"
python tools/pack_recordings.py "$studyWorkspace\Benjamin-AC-2027-Orion" "$output"
```

These optional tools consume the historical study directories and rendered media. They verify the recordings against the capture reports. The original external engineering inputs and media exports are unnecessary to rebuild the two-car ZIP. Access to the team's BobSim Docker environment is necessary only for new reference simulations.
