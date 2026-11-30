# Install LHRe DIL @TAG@ for Assetto Corsa on Windows

Give this file to Codex on the PC that runs the original Assetto Corsa. Save `LHRe-DIL-@TAG@.zip` in the same folder. Ask Codex to install the car.

## Instructions for Codex

1. Locate the named ZIP beside this guide or in the user's Downloads folder. Use the file from the team's release. @VERIFY@
2. Extract the ZIP into a new, empty temporary directory using Windows PowerShell `Expand-Archive -LiteralPath`. Read the bundled `install.ps1`. If the user supplied this guide from an already extracted release, use the adjacent installer and manifest.
3. From that directory, run the following command and check the exit code. The execution-policy setting applies to this child process.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   ```

4. The installer searches Steam libraries and verifies the car files. If it finds multiple game installations, ask which one to use. If the game is elsewhere, rerun with `-AssettoRoot "D:\path\to\assettocorsa"`. If a driving session is running, ask the driver to close it. If Windows denies access, report the destination and ask for permission before elevating.
5. Report the installed version, car path and any backup path printed by the installer. In Assetto Corsa or Content Manager, select **LHRe DIL - Nightwatch** under **Longhorn Racing Electric**. The default compound is **Hoosier R20 Round 9**.

The car ID is `lhre_dil`. Upgrades use the same ID. Previous installations with different contents are retained under `.lhre-dil\backups` in the game folder. An identical install can be run again. The teammate needs only Assetto Corsa, Windows PowerShell and the release files.
