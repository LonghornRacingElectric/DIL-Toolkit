# Install Benjamin 2027 for Assetto Corsa · v1.0.0

[Driver ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0/Benjamin-AC-2027-v1.0.0.zip) · [Release and checksums](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/tag/benjamin-ac-v1.0.0) · [Independent copy of this guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.0.0/Benjamin-AC-2027/downloads/Install-Benjamin-AC-2027-v1.0.0.md)

**ZIP SHA-256** `88627215cef62eb93014ad274ac13ca840da333a8094926d9c9faa01c2c3f1f9`

**Installer SHA-256** `3328c5e4ec9c4348fb636c3c6e029135699937988d6b827cb9172ad627af737a`

## Give this to Codex on the simulator PC

> Install both Benjamin 2027 cars for the original Assetto Corsa on this Windows PC. Follow this guide for v1.0.0. Get the matching driver ZIP if needed. Check the prerequisites and hashes, install the cars, pad and audio app, then verify them. Keep my existing cars, wheel settings, VR profile and saved setups. Back up a previous Benjamin install before replacing it. If a purchase, sign-in or incompatible local edit needs my decision, tell me what you found. Report the two car names, CSP version, verification result, backup path and anything you could not test.

## 1. Prepare the simulator

1. Locate the licensed Steam edition of [Assetto Corsa](https://store.steampowered.com/app/244210/Assetto_Corsa/) on Windows. Use the original 64-bit game with `acs.exe`. Competizione and EVO use different formats. If the owner already has a license, install through Steam and start the original game once. Let Steam finish first-run setup. Keep the existing Documents profile.
2. Check [Custom Shaders Patch](https://acstuff.club/patch/) (CSP). The validated combination uses AC 1.16.x 64-bit and **CSP 0.2.11, build 3465**. Check the redistributable listed by CSP, including the Microsoft Visual C++ 2015-compatible x86 runtime. Install missing prerequisites from the official vendor. Preserve a working patch on a shared rig. Report a different version and test it before proposing a downgrade.
3. [Content Manager Lite](https://acstuff.club/app/) is the recommended launcher. Its page lists its Windows prerequisites. Point it at the game folder. If CSP is missing, use **Settings → Custom Shaders Patch → About & Updates** to install the tested version, or follow the official CSP distribution instructions. Confirm the patch is active. Enable extended physics for the practice session where the launcher offers that option. The car uses [CSP physics scripts](https://github.com/ac-custom-shaders-patch/acc-extension-config/wiki/Cars-%E2%80%93-Physics-Scripts).
4. Close the driving session and launcher normally. Leave Steam running. Work as the current user. Do not change Windows execution policy globally. The player ZIP needs no earlier DIL, Python, Git, BobSim, Docker, CAD source, external driver or telemetry bridge.

## 2. Check and extract the download

Use **Windows PowerShell 5.1** or PowerShell 7. Start in the folder containing the *external* versioned Markdown file. This block downloads the ZIP only if absent, verifies it against this guide, and extracts it into a new temporary folder. A mismatch stops the install. If the owner supplied an extracted package, get the external guide and check the installer digest before running it.

```powershell
$ErrorActionPreference = 'Stop'
$name = 'Benjamin-AC-2027-v1.0.0'
$guide = Join-Path $PWD.Path ("Install-" + $name + ".md")
$zip = Join-Path $PWD.Path ($name + ".zip")
$spec = Get-Content -LiteralPath $guide -Encoding UTF8 -Raw
$expected = [regex]::Match($spec, '(?m)^\*\*ZIP SHA-256\*\* \x60([0-9a-f]{64})\x60').Groups[1].Value
if (!$expected) { throw 'Get the companion guide from the release page.' }
if (!(Test-Path -LiteralPath $zip)) {
    $base = 'https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.0.0'
    Invoke-WebRequest -UseBasicParsing -Uri "$base/$name.zip" -OutFile $zip
}
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP checksum mismatch. Stop and get a new copy from the tagged release.'
}
$work = Join-Path $env:TEMP ('Benjamin-' + [guid]::NewGuid().ToString('N'))
Expand-Archive -LiteralPath $zip -DestinationPath $work
Set-Location -LiteralPath (Join-Path $work $name)
```

If you already extracted a trusted ZIP, start the next block in the folder with `Install-Benjamin.ps1` and `manifest.json`. Keep the `assettocorsa` subfolder there. Do not drag the repository or the engineering archive into Content Manager.

## 3. Install both cars

The installer scans Steam libraries. If it finds multiple copies or no copy, set `$options = @('-GameRoot', 'D:\SteamLibrary\steamapps\common\assettocorsa')` with the actual folder. Use the same options for every command.

```powershell
$ErrorActionPreference = 'Stop'
$installer = Join-Path $PWD.Path 'Install-Benjamin.ps1'
if ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash -ne '3328c5e4ec9c4348fb636c3c6e029135699937988d6b827cb9172ad627af737a') {
    throw 'Installer digest mismatch.'
}
$options = @()
function Invoke-BenjaminInstall {
    & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $installer @options @args
    if ($LASTEXITCODE -ne 0) { throw 'Benjamin installer stopped. Read the preceding output.' }
}
Invoke-BenjaminInstall -CheckOnly
```

Inspect the reported destination and any existing folders. On a clean or matching install, run the following commands.

```powershell
Invoke-BenjaminInstall
Invoke-BenjaminInstall -VerifyOnly
```

If this is a known previous Benjamin install, use `Invoke-BenjaminInstall -BackupAndReplace` in place of the first command, then run `Invoke-BenjaminInstall -VerifyOnly`. Review unexpected custom skins or data with the owner. The upgrade saves the complete previous folders, including extra files. It replaces each folder as a unit. It never merges old physics or rewrites the controls profile.

Expect **119 verified files** across four folders. Record the printed backup path.

| Destination relative to the game folder | What to select |
|---|---|
| `content\cars\lhre_benjamin27_r20` | Benjamin 2027 \| Correlation ON |
| `content\cars\lhre_benjamin27_r20_off` | Benjamin 2027 \| Correlation OFF |
| `content\tracks\lhre_benjamin27_lab` | LHRe \| Benjamin Dynamics Pad |
| `apps\lua\Benjamin27Audio` | Benjamin 27 Audio, automatic background app |

## 4. Test the two entries

1. Reopen Content Manager. In **Drive → Practice** search for **Benjamin 2027** under LHRe. Use the No. 27 carbon and burnt-orange skin. Select **LHRe | Benjamin Dynamics Pad**, dry weather and no opponents. Start with the car marked **Correlation ON**.
2. Select the cockpit view with the steering wheel visible. In **Setup → DRIVER**, use **Pedals 0** and **Mirror right R20 0** for both cars. Load defaults separately for each car. The car selection fixes correlation. The dashboard reads **CORR ON** or **CORR OFF** from the live physics. A persistent **CHECK CSP** or blank dash needs investigation.
3. Both cars take live steering, brake and accelerator inputs. From neutral, shift up once into **D**. There is one forward gear. With the rig operator ready, check a small steering input, gentle acceleration and braking. The test driver from the videos is absent. Do not move an unattended wheel or change the rig's force-feedback settings. **Pedals 1** reduces accelerator and brake authority for practice. It needs more stopping distance and displays **PRAC ON** or **PRAC OFF**.
4. Check the dash and motor sound. Keep **Car Components** and **Engine** audible. Enable **Benjamin 27 Audio** if the launcher has disabled it. Restart the session after changes to the saved audio levels. There is no native engine bank. The app uses seven Orion samples and only runs for these two cars.
5. Exit practice, select the other car and repeat. For comparisons, use 100% grip, 20 °C air and road, zero wind and identical assists. Turn off ABS, traction control, stability control, tire wear, fuel use and damage. Keep the same hardware profile. These are dry 12 psi R20 models with zero aero.
6. Check `Documents\Assetto Corsa\logs\custom_shaders_patch.log` after each session. Look for `Benjamin27 physics` with the selected ID and mode, `R20 Hybrid 12 psi` and seven `Benjamin27 Orion sample` lines with `valid=true`. Above 1,200 rpm the app reports the sample count running. Inspect Lua errors. Run `Invoke-BenjaminInstall -VerifyOnly` again after closing AC. Report file verification separately from driving, wheel and VR checks.

## Recovery and optional track

For an undo, close AC and pass the exact backup directory from this install to `Invoke-BenjaminInstall -RestoreFrom 'FULL_BACKUP_PATH'`. The path lives under `.lhre-benjamin27` inside the game folder. Restore checks the saved files and saves the current folders before switching. A fresh-install backup restores the absence of the four folders. Keep the backup until the owner accepts both cars.

If Steam discovery fails, use Steam's **Browse local files** action and pass the directory containing `acs.exe`. If CSP detection fails, check the patch installation and the game root. Never use a random replacement DLL. If an operation stops midway, keep the printed backup directory and examine `before.json` before attempting recovery.

The [Michigan AutoX ’18 beta](https://www.overtake.gg/downloads/fsae-michigan-autox-18-beta.21013/) used in the videos is optional. Obtain it from its author and follow the track instructions if the driver wants it. The expected folder is `content\tracks\fsae_michigan18`. The included dynamics pad works on its own.
