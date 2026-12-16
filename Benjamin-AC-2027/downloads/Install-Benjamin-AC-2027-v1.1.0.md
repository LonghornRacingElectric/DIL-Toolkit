# Install 2027 for Assetto Corsa · v1.1.0

[Driver ZIP](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.1.0/Benjamin-AC-2027-v1.1.0.zip) · [Release and checksums](https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/tag/benjamin-ac-v1.1.0) · [Independent copy of this guide](https://github.com/LonghornRacingElectric/DIL-Toolkit/blob/benjamin-ac-v1.1.0/Benjamin-AC-2027/downloads/Install-Benjamin-AC-2027-v1.1.0.md)

**ZIP SHA-256** `8d6f1d4a8b9a9ff5ff6b2846ae155b10de98706e83d1cbfdd262bd782ee9a7ba`

**Installer SHA-256** `d03339985e4e7e972f0c429b4022f2aaab2ced4f1ade8a0efb044c84e51e9e47`

## Give this to Codex on the simulator PC

> Install both 2027 cars for the original Assetto Corsa on this Windows PC. Follow this guide for v1.1.0. Get the matching driver ZIP if needed. Check the prerequisites and hashes, install the cars, pad and audio app, then verify them. Keep my existing cars, wheel settings, VR profile and saved setups. Back up a previous 2027 install before replacing it. If a purchase, sign-in or incompatible local edit needs my decision, tell me what you found. Report the two car names, CSP version, verification result, backup path and anything you could not test.

## 1. Prepare the simulator

1. Locate the licensed Steam edition of [Assetto Corsa](https://store.steampowered.com/app/244210/Assetto_Corsa/) on Windows. Use the original 64-bit game with `acs.exe`. Competizione and EVO use different formats. If the owner already has a license, install through Steam and start the original game once. Let Steam finish first-run setup. Keep the existing Documents profile.
2. Check [Custom Shaders Patch](https://acstuff.club/patch/) (CSP). The validated combination uses AC 1.16.x 64-bit and **CSP 0.2.11, build 3465**. Check the redistributable listed by CSP, including the Microsoft Visual C++ 2015-compatible x86 runtime. Install missing prerequisites from the official vendor. Preserve a working patch on a shared rig. Report a different version and test it before proposing a downgrade.
3. [Content Manager Lite](https://acstuff.club/app/) is the recommended launcher. Its page lists its Windows prerequisites. Point it at the game folder. If CSP is missing, use **Settings → Custom Shaders Patch → About & Updates** to install the tested version, or follow the official CSP distribution instructions. Confirm the patch is active. Enable extended physics for the practice session where the launcher offers that option. The car uses [CSP physics scripts](https://github.com/ac-custom-shaders-patch/acc-extension-config/wiki/Cars-%E2%80%93-Physics-Scripts).
4. Close the driving session and launcher normally. Leave Steam running. Work as the current user. Do not change Windows execution policy globally. The player ZIP needs no earlier DIL, Python, Git, BobSim, Docker, CAD source, external driver or telemetry bridge.

## 2. Check and extract the download

Use **Windows PowerShell 5.1** or PowerShell 7. Start in the folder containing the *external* versioned Markdown file. This block downloads the ZIP if it is missing. It checks the digest before it extracts the files into a new temporary folder. A mismatch stops the install. If the owner supplied an extracted package, get the external guide and check the installer digest before running it.

```powershell
$ErrorActionPreference = 'Stop'
$name = 'Benjamin-AC-2027-v1.1.0'
$guide = Join-Path $PWD.Path ("Install-" + $name + ".md")
$zip = Join-Path $PWD.Path ($name + ".zip")
$spec = Get-Content -LiteralPath $guide -Encoding UTF8 -Raw
$expected = [regex]::Match($spec, '(?m)^\*\*ZIP SHA-256\*\* \x60([0-9a-f]{64})\x60').Groups[1].Value
if (!$expected) { throw 'Get the companion guide from the release page.' }
if (!(Test-Path -LiteralPath $zip)) {
    $base = 'https://github.com/LonghornRacingElectric/DIL-Toolkit/releases/download/benjamin-ac-v1.1.0'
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
if ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash -ne 'd03339985e4e7e972f0c429b4022f2aaab2ced4f1ade8a0efb044c84e51e9e47') {
    throw 'Installer digest mismatch.'
}
$options = @()
function Invoke-BenjaminInstall {
    & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $installer @options @args
    if ($LASTEXITCODE -ne 0) { throw '2027 installer stopped. Read the preceding output.' }
}
Invoke-BenjaminInstall -CheckOnly
```

Inspect the reported destination and any existing folders. On a clean or matching install, run the following commands.

```powershell
Invoke-BenjaminInstall
Invoke-BenjaminInstall -VerifyOnly
```

If this PC has v1.0.2, v1.0.1, v1.0.0 or another known previous 2027 install, use `Invoke-BenjaminInstall -BackupAndReplace` in place of the first command, then run `Invoke-BenjaminInstall -VerifyOnly`. Review unexpected custom skins or data with the owner. The upgrade saves the complete previous folders, including extra files. It replaces each folder as a unit. It never merges old physics or rewrites the controls profile.

Expect **121 verified files** across four folders. Record the printed backup path.

| Destination relative to the game folder | What to select |
|---|---|
| `content\cars\lhre_benjamin27_r20` | 2027 \| Correlation ON |
| `content\cars\lhre_benjamin27_r20_off` | 2027 \| Correlation OFF |
| `content\tracks\lhre_benjamin27_lab` | LHRe \| 2027 Dynamics Pad |
| `apps\lua\Benjamin27Audio` | 2027 Audio, automatic background app |

## 4. Test the two entries

1. Reopen Content Manager. In **Drive → Practice** search for **2027** under LHRe. Use the No. 27 carbon and burnt-orange skin. Select **LHRe | 2027 Dynamics Pad**, dry weather and no opponents. Start with **Correlation OFF** for the native AC chassis response.
2. Select the cockpit view with the steering wheel visible. In **Setup → DRIVER**, use **Pedals 0** and **Mirror right R20 1** for both cars. These are the defaults. The dash shows **PAIR**. An older saved setup can override them. If needed, load defaults separately on each car. Preserve any personal setups when you do this. The car selection fixes correlation. The dashboard reads **CORR ON** or **CORR OFF** from the live physics. A persistent **CHECK CSP** or blank dash needs investigation.
3. Both cars take live steering, brake and accelerator inputs. From neutral, shift up once into **D**. There is one forward gear. With the rig operator ready, check a small steering input, gentle acceleration and braking. The test driver from the videos is absent. Do not move an unattended wheel or change the rig's force-feedback settings. **Pedals 0** gives progressive throttle and 45% of the old peak braking torque. **Pedals 1** retains the practice ramp, 65% throttle cap and practice brakes. **Pedals 2** gives linear throttle and the same brakes as 0. The dash shows **PRAC** for 1 and **LIN** for 2. All modes taper drive torque near 75 mph (121 km/h).
4. Check the dash and motor sound. Keep **Car Components** and **Engine** audible. Enable **2027 Audio** if the launcher has disabled it. Restart the session after changes to the saved audio levels. There is no native engine bank. The app uses seven Orion samples and only runs for these two cars.
5. Exit practice, select the other car and repeat. For comparisons, use 100% grip, 20 °C air and road, zero wind and identical assists. Turn off ABS, traction control, stability control, tire wear, fuel use and damage. Keep the same hardware profile. Both cars use dry 12 psi R20 tires, rolling resistance and wingless body drag with zero downforce. The mesh still shows wings.
6. Check `Documents\Assetto Corsa\logs\custom_shaders_patch.log` after each session. Look for `Benjamin27 physics` with the selected ID and mode, `R20 Hybrid 12 psi` and seven `Benjamin27 Orion sample` lines with `valid=true`. Above 1,200 rpm the app reports the sample count running. Inspect Lua errors. Run `Invoke-BenjaminInstall -VerifyOnly` again after closing AC. Report file verification separately from driving, wheel and VR checks.

## 5. Check the wheel

The car sends the front R20 aligning moments through AC's steering system. It keeps your wheel profile, global gain, effects, filtering and per-car gains. The installer does not change any of them. Use your rig's normal low-force commissioning procedure. Check the direction at low speed with the operator at the rig. Stop if the wheel pulls away from center or oscillates. A parked car produces little steering effort. Test a gentle turn while moving.

The following optional script only reads the saved controls, car gains and latest session log. It does not send force commands. Use it from the extracted package after driving one of these cars.

~~~powershell
$check = Join-Path $PWD.Path 'Check-2027Wheel.ps1'
if ((Get-FileHash -LiteralPath $check -Algorithm SHA256).Hash -ne '7e3bee6102610fe2e1aed5dad39d2f961c711764f01b20c56f56565d0454586c') {
    throw 'Wheel check digest mismatch.'
}
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $check
~~~

If feedback is missing, compare with a standard AC car on the same wheel profile. Check that the selected steering device is the wheelbase. Check the saved gain for each car. A zero gain mutes the signal. A successful DirectInput effect in the log does not establish that the wheel moved. Keep gain changes under the rig operator's control.

## 6. If the car revs in D or OFF crashes

1. Check the brake input in Content Manager with both feet off the pedals. It must read zero. Check each axis separately. If the brake reads full at rest and zero when pressed, correct its inversion. Save the original profile first. Never disable the brake.
2. In solo practice, select D and apply 25% throttle. The orange bar shows brake input. Below 3 km/h, **BRAKE** shows overlap above 5% on both pedals. The CSP log records sustained overlap as `2027 pedal overlap`. Check the brake axis again if this appears with your foot off the brake. If the brake reads zero, record the dash, track, assists and CSP build.
3. If OFF crashes, save `log.txt`, `errors.txt` and `custom_shaders_patch.log` from the AC logs folder before restarting. Record the crash dialog and CSP build. Share only relevant excerpts after removing personal paths.
4. For a crash confined to the OFF entry, close AC and Content Manager. Use the section 3 function in the same PowerShell session. Run the following commands only for this diagnostic.

```powershell
Invoke-BenjaminInstall -BackupAndReplace -SwapCarSlots
Invoke-BenjaminInstall -VerifyOnly -SwapCarSlots
```

5. Select **Correlation OFF** again. The original ON folder now runs OFF. The original OFF folder runs ON. The saved setups stay with each folder. Load defaults. Confirm **CORR OFF** on the dash. Stop if the label disagrees. Record whether the crash follows the mode or the folder.
6. Close AC and Content Manager. Restore the backup printed by the swap command as described below. Run `Invoke-BenjaminInstall -VerifyOnly` to confirm the standard layout.

This build limits stored tire deflection during extreme wheelspin below 2 m/s. It blends audio toward road speed on lift. The dashboard still reports shaft RPM. Repeat high-slip checks before using this build for correlation.

## Recovery and optional track

For an undo, close AC and pass the exact backup directory from this install to `Invoke-BenjaminInstall -RestoreFrom 'FULL_BACKUP_PATH'`. The path lives under `.lhre-benjamin27` inside the game folder. Restore checks the saved files and saves the current folders before switching. A fresh-install backup restores the absence of the four folders. Keep the backup until the owner accepts both cars.

If Steam discovery fails, use Steam's **Browse local files** action and pass the directory containing `acs.exe`. If CSP detection fails, check the patch installation and the game root. Never use a random replacement DLL. If an operation stops midway, keep the printed backup directory and examine `before.json` before attempting recovery.

The [Michigan AutoX ’18 beta](https://www.overtake.gg/downloads/fsae-michigan-autox-18-beta.21013/) used in the videos is optional. Obtain it from its author and follow the track instructions if the driver wants it. The expected folder is `content\tracks\fsae_michigan18`. The included dynamics pad works on its own.
