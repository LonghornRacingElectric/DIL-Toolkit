# Working on the LHRe DIL

- Start with the root README for the car identity, release procedure and asset credits. A teammate who supplies a release ZIP and Markdown wants an installation. Follow the versioned Markdown packaged for that release.
- Edit production physics in `LHRe DIL v0.32 (2026)/data/` and runtime art, sound or UI in `car-assets/`. Keep older named setups available for historical comparisons. Keep the same `lhre_dil` ID through compatible releases.
- Keep the Round 9 R20 active for player and AI. Keep the load curves and v10 reference coefficients on the same grip scale. For an intentional calibration change, update the references and validation in `tools/release.py` and explain the change in the release notes.
- Every runtime asset belongs in Git or the base game. Commit required LUTs, meshes, sound banks, mappings and livery files. Resolve new references during the build. Keep workstation paths, live Steam data, donor-install lookups and network downloads out of the build.
- Build and test the committed candidate before tagging. Follow the README for SemVer and immutable tags. Change `VERSION` before releasing changed inputs. Preserve unrelated worktree changes. Push tags and upload assets only when publication is requested.
- Test the installer against a fresh game layout and an existing installation. Keep upgrades recoverable, keep the original MFTC3 available to the driver, and verify all release-car files before accepting an installation.
