# Longhorn Racing Electric DIL

**LHRe DIL - Nightwatch** is the team's driver-in-the-loop car for the original Windows version of Assetto Corsa. Its stable car ID is `lhre_dil`. The full car installs alongside MAD Formula Team's MFTC3. It includes one MFTC3 Lava livery.

## Install a release

Download **LHRe-DIL-vX.Y.Z.zip** and **Install-LHRe-DIL-vX.Y.Z.md** from the same team release. Save them in one folder and give the Markdown file to Codex on the simulator PC. Ask Codex to install the car. The guide includes the expected ZIP checksum. Codex can also use the guide inside an extracted ZIP.

The installer discovers Steam libraries, verifies the car against its SHA-256 manifest, and reports the installed version. If an upgrade replaces a local car, the installer prints a backup path. To roll back to a released version, run its installer. To restore a customized backup, close the game, move the current `content/cars/lhre_dil` aside and return the backup to that path.

## Physics and assets

The production physics source is `LHRe DIL v0.32 (2026)/data/`. Its historical directory name is independent of the release version. Runtime graphics, audio, livery and UI files live in `car-assets/`. The builder sets the UI version from `VERSION`.

Both axles default to Hoosier 43075 R20 Round 9, 7-inch rim, 12 psi. The AC calibration uses the hybrid MF5.2 source with SHA-256 `9e854e0c68ffe8533ceb5b266a0166dddfa80ea07f81c5ac18eaa0eff1831e0e`. The load curves and AC reference coefficients already include the LapSim friction scale of **0.6225437130779028**. At 667 N the longitudinal and lateral coefficients are 1.32004482 and 1.52042885. R25B-derived thermal, wear and transient parameters remain proxies. The production motor limiter is 5,600 rpm. Diffuser ground-height multipliers are unset because the historical setup referenced two absent tables.

Version 1.0.1 ships `proview_nodes.ini` with the same Windows line endings Assetto Corsa writes on load. This keeps a repeat install after a drive idempotent.

MAD Formula Team created the MFTC3 models, audio and original livery. LHRe supplies the DIL setup and release tooling. The LHRe maintainer confirmed permission to redistribute the included MFTC3 assets in public releases. Credit the original creators in derivative releases. [Original MFTC3 release](https://www.overtake.gg/downloads/mad-formula-team-mftc3.36690/)

## Cut a release

Use Git and Python 3.10+ with its standard library. The build reads pinned Git blobs locally. An installed game, sibling repository, package manager, and network connection are unnecessary for building. The ZIP uses stored entries, sorted names, fixed timestamps and fixed file modes so clean checkouts produce identical bytes.

1. Update `VERSION` and the intended release inputs, then commit. Use `MAJOR.MINOR.PATCH`. Increment major for an incompatible installer or car-ID change, minor for a compatible vehicle calibration or new feature, and patch for a compatible fix. The first complete installable package is v1.0.0. Earlier directory names describe historical setups. [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
2. Run `python tools/release.py --candidate`. On Windows, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/test-install.ps1 -Zip dist/LHRe-DIL-vX.Y.Z.zip` with the actual version. For car asset or physics changes, load the package in an AC practice session and check the selected car and compound.
3. Run `python tools/release.py --tag`. This writes an annotated local tag `vX.Y.Z` on the exact commit and records the ZIP SHA-256 in the tag. The command prints the ZIP path and writes the matching Markdown beside it in `dist/`. Tags are immutable. Bump the version for changed contents.
4. To publish on the public GitHub repository, push the reviewed commit to the team's release branch, then deliberately push the exact version tag. The tag workflow rebuilds the ZIP, checks its digest against the annotated tag, exercises the Windows installer and publishes both downloads as assets of a GitHub Release. GitHub Actions needs permission to write release contents.

   ```powershell
   $tag = 'v' + (Get-Content VERSION -Raw).Trim()
   git push origin "refs/tags/$tag"
   ```

To reproduce a release, check out its tag in a clean clone and run `python tools/release.py`. Compare the printed SHA-256 to the tag annotation and the downloadable guide.
