# Windows PowerShell 5.1 or PowerShell 7. Run the copy inside the release ZIP.
[CmdletBinding(DefaultParameterSetName='Install')]
param(
    [string]$GameRoot,
    [switch]$SwapCarSlots,
    [Parameter(ParameterSetName='Check',Mandatory=$true)][switch]$CheckOnly,
    [Parameter(ParameterSetName='Verify',Mandatory=$true)][switch]$VerifyOnly,
    [Parameter(ParameterSetName='Install')][switch]$BackupAndReplace,
    [Parameter(ParameterSetName='Restore',Mandatory=$true)][string]$RestoreFrom
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$version = '@VERSION@'
$manifestDigest = '@DIGEST@'
$roots = @('content\cars\lhre_benjamin27_r20','content\cars\lhre_benjamin27_r20_off','content\tracks\lhre_benjamin27_lab','apps\lua\Benjamin27Audio')
$source = Join-Path $PSScriptRoot 'assettocorsa'
$manifest = Join-Path $PSScriptRoot 'manifest.json'

function Assert-OrdinaryPath([string]$Path) {
    $current = [IO.Path]::GetFullPath($Path)
    while ($current) {
        $item = Get-Item -LiteralPath $current -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Linked folder or file refused: $current"
        }
        $current = [IO.Path]::GetDirectoryName($current)
    }
}

function Get-Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

# Visit one level at a time. Do not follow junctions, including inside an old car.
function Add-Tree($Map, [string]$Base, [string]$Relative) {
    $dir = if ($Relative) { Join-Path $Base $Relative } else { $Base }
    $info = Get-Item -LiteralPath $dir -Force
    if (!$info.PSIsContainer -or ($info.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Ordinary directory required: $dir"
    }
    foreach ($item in (Get-ChildItem -LiteralPath $dir -Force)) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Linked entry refused: $($item.FullName)"
        }
        $key = if ($Relative) { $Relative + '\' + $item.Name } else { $item.Name }
        if ($item.PSIsContainer) { Add-Tree $Map $Base $key }
        else { $Map.Add($key,(Get-Digest $item.FullName)) }
    }
}

function Get-State([string]$Base) {
    $state = [ordered]@{ roots = @(); files = @{} }
    foreach ($rel in $roots) {
        $path = Join-Path $Base $rel
        Assert-OrdinaryPath $path
        if (Test-Path -LiteralPath $path) {
            $state.roots += $rel
            Add-Tree $state.files $Base $rel
        }
    }
    return $state
}

function Compare-State($Expected, $Actual) {
    foreach ($rel in $roots) {
        if (($rel -in $Expected.roots) -ne ($rel -in $Actual.roots)) { "Folder differs: $rel" }
    }
    foreach ($k in $Expected.files.Keys) {
        if ($Expected.files[$k] -ne $Actual.files[$k]) { "Missing or changed: $k" }
    }
    foreach ($k in $Actual.files.Keys) {
        if (!$Expected.files.ContainsKey($k)) { "Extra file: $k" }
    }
}

function Assert-State($Expected, $Actual, [string]$What) {
    $issues = @(Compare-State $Expected $Actual)
    if ($issues.Count) { throw "$What failed verification ($($issues.Count) differences). $($issues[0])" }
}

function Find-Game([string]$Given) {
    if ($Given) { return (Get-Item -LiteralPath $Given -Force).FullName }
    $locations = @()
    if ($env:BB_AC) { $locations += $env:BB_AC }
    $steam = @()
    foreach ($key in @('HKCU:\Software\Valve\Steam','HKLM:\SOFTWARE\WOW6432Node\Valve\Steam','HKLM:\SOFTWARE\Valve\Steam')) {
        foreach ($value in @('SteamPath','InstallPath')) {
            try { $path = Get-ItemPropertyValue -LiteralPath $key -Name $value -ErrorAction Stop }
            catch { continue }
            if ($path) { $steam += $path }
        }
    }
    foreach ($base in @([Environment]::GetFolderPath('ProgramFilesX86'), $env:ProgramFiles)) {
        if ($base) { $steam += Join-Path $base 'Steam' }
    }
    foreach ($path in ($steam | Select-Object -Unique)) {
        $locations += Join-Path $path 'steamapps\common\assettocorsa'
        $vdf = Join-Path $path 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf -PathType Leaf) {
            foreach ($line in (Get-Content -LiteralPath $vdf -Encoding UTF8)) {
                if ($line -match '^\s*"(?:path|\d+)"\s+"([A-Za-z]:[^"]+)"') {
                    $locations += Join-Path ($Matches[1].Replace('\\','\')) 'steamapps\common\assettocorsa'
                }
            }
        }
    }
    $found = @(foreach ($item in $locations) {
        if (Test-Path -LiteralPath (Join-Path $item 'acs.exe') -PathType Leaf) {
            (Get-Item -LiteralPath $item).FullName
        }
    })
    $found = @($found | Sort-Object -Unique)
    if ($found.Count -ne 1) { throw "Found $($found.Count) AC installs. Pass -GameRoot with the full path containing acs.exe." }
    return $found[0]
}

function Assert-Closed {
    if (Get-Process -Name acs,acs_x86 -ErrorAction SilentlyContinue) {
        throw 'Close the driving session normally before installing or restoring.'
    }
}

function New-Parent([string]$Path) {
    Assert-OrdinaryPath $Path
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path))
}

function Move-Root([string]$From, [string]$To, [string]$Relative) {
    if ($Relative -notin $roots) { throw 'Unexpected component.' }
    $a = Join-Path $From $Relative
    $b = Join-Path $To $Relative
    Assert-OrdinaryPath $a
    New-Parent $b
    [IO.Directory]::Move($a,$b)
}

# Validate the manifest before accepting its file names. Compare the entire payload.
Assert-OrdinaryPath $manifest
Assert-OrdinaryPath $source
if ((Get-Digest $manifest) -ne $manifestDigest) { throw 'Package manifest changed. Get a clean release ZIP.' }
$meta = Get-Content -LiteralPath $manifest -Raw -Encoding UTF8 | ConvertFrom-Json
if ($meta.version -ne $version) { throw 'Release version mismatch.' }
$wanted = [ordered]@{ roots = $roots; files = @{} }
foreach ($entry in $meta.files.PSObject.Properties) {
    $key = $entry.Name.Replace('/','\')
    if (($key -match '(^|\\)\.\.?(\\|$)|[:*?]') -or !($roots | Where-Object { $key.StartsWith($_ + '\') })) {
        throw "Unsafe release path: $key"
    }
    $wanted.files.Add($key,$entry.Value)
}
$packaged = @{}
Add-Tree $packaged $source ''
Assert-State $wanted @{roots=$roots;files=$packaged} 'Release payload'
# Optional diagnostic for a crash confined to one AC car ID. Keep both
# sets of meshes and LOD paths in place. Swap mode, UI and in-game label.
$swapFiles = @('data\script.lua','data\car.ini','ui\ui_car.json')
if ($SwapCarSlots) {
    if ($RestoreFrom) { throw 'Restore without -SwapCarSlots.' }
    foreach ($file in $swapFiles) {
        $a = Join-Path $roots[0] $file
        $b = Join-Path $roots[1] $file
        $wanted.files[$a],$wanted.files[$b] = $wanted.files[$b],$wanted.files[$a]
    }
    Write-Output 'Diagnostic slot swap: original ON ID runs OFF. Confirm CORR OFF on the dash.'
}
$game = Find-Game $GameRoot
Assert-OrdinaryPath $game
Write-Output "2027 AC DIL v$version | $game"
if (!(Test-Path -LiteralPath (Join-Path $game 'acs.exe') -PathType Leaf)) { throw 'Missing 64-bit Assetto Corsa (acs.exe).' }
foreach ($rel in @('content\cars','content\tracks')) {
    if (!(Test-Path -LiteralPath (Join-Path $game $rel) -PathType Container)) { throw "Missing AC directory: $rel" }
}
if (!$RestoreFrom) {
    foreach ($rel in @('dwrite.dll','extension\config\general.ini','extension\internal\lua.zip')) {
        if (!(Test-Path -LiteralPath (Join-Path $game $rel) -PathType Leaf)) {
            throw "Install Custom Shaders Patch (tested 0.2.11) first. Missing $rel."
        }
    }
    $csp = (Get-Item -LiteralPath (Join-Path $game 'dwrite.dll')).VersionInfo
    if ($csp.ProductName -notmatch 'Custom Shaders Patch') { throw 'dwrite.dll is not identifiable as Custom Shaders Patch. Check CSP installation.' }
    Write-Output "CSP $($csp.FileVersion) detected. Check extended physics in the launcher."
    if ($csp.FileVersion -ne '0.2.11.0') { Write-Warning 'CSP version differs from the validated 0.2.11.0. Verify physics, dash and sound in practice.' }
}
$before = Get-State $game
$diff = @(Compare-State $wanted $before)
if (!$RestoreFrom -and !$diff.Count) {
    Write-Output "Verified $($wanted.files.Count) files in all four components. Already installed. No changes."
    return
}
if ($VerifyOnly) { throw "Installed files differ ($($diff.Count)). $($diff[0])" }
if ($CheckOnly) {
    Write-Output "Payload verified. Found $($before.roots.Count) existing components. $($diff.Count) differences. No changes."
    $diff | Select-Object -First 8
    return
}
if (!$RestoreFrom -and $before.roots.Count -and !$BackupAndReplace) {
    throw "Existing 2027 folders differ. $($diff[0]). Inspect them first. Use -BackupAndReplace to save and replace the four folders."
}
Assert-Closed
$vault = Join-Path $game '.lhre-benjamin27'
Assert-OrdinaryPath $vault
if ($RestoreFrom) {
    $save = (Get-Item -LiteralPath $RestoreFrom -Force).FullName
    Assert-OrdinaryPath $save
    if ([IO.Path]::GetDirectoryName($save) -ne $vault -or [IO.Path]::GetFileName($save) -notmatch '^backup-[0-9a-f]{32}$') {
        throw 'Restore requires a 2027 backup folder from this game installation.'
    }
    $source = Join-Path $save 'original'
    $record = Join-Path $save 'before.json'
    Assert-OrdinaryPath $record
    $snapshot = Get-Content -LiteralPath $record -Raw -Encoding UTF8 | ConvertFrom-Json
    $saved = [ordered]@{ roots = @($snapshot.roots); files = @{} }
    foreach ($item in $snapshot.files.PSObject.Properties) { $saved.files.Add($item.Name,$item.Value) }
    $wanted = Get-State $source
    Assert-State $saved $wanted 'Backup'
    if (@(Compare-State $wanted $before).Count -eq 0) { Write-Output 'Backup already matches. No changes.'; return }
}
# Stage on the destination volume. Renames never merge two car directories.
[void][IO.Directory]::CreateDirectory($vault)
Assert-OrdinaryPath (Join-Path $vault 'install.lock')
$lock = [IO.File]::Open((Join-Path $vault 'install.lock'),'OpenOrCreate','ReadWrite','None')
try {
    $txn = Join-Path $vault ('backup-' + [Guid]::NewGuid().ToString('N'))
    $old = Join-Path $txn 'original'
    $stage = Join-Path $txn 'stage'
    [void][IO.Directory]::CreateDirectory($stage)
    [void][IO.Directory]::CreateDirectory($old)
    Write-Output "Backup: $txn"
    $before | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $txn 'before.json') -Encoding UTF8
    foreach ($rel in $wanted.roots) {
        $dest = Join-Path $stage $rel
        New-Parent $dest
        Copy-Item -LiteralPath (Join-Path $source $rel) -Destination $dest -Recurse -Force
    }
    if ($SwapCarSlots) {
        foreach ($file in $swapFiles) {
            foreach ($i in 0,1) {
                $src = Join-Path (Join-Path $source $roots[1-$i]) $file
                $dst = Join-Path (Join-Path $stage $roots[$i]) $file
                Copy-Item -LiteralPath $src -Destination $dst -Force
            }
        }
    }
    Assert-State $wanted (Get-State $stage) 'Staged copy'
    Assert-State $before (Get-State $game) 'Pre-install state'
    Assert-Closed
    $moved = @()
    $added = @()
    try {
        foreach ($rel in $before.roots) { Move-Root $game $old $rel; $moved += $rel }
        Assert-State $before (Get-State $old) 'Backup'
        foreach ($rel in $wanted.roots) { Move-Root $stage $game $rel; $added += $rel }
        Assert-State $wanted (Get-State $game) 'Installed copy'
    } catch {
        $failure = $_.Exception.Message
        foreach ($rel in $added) { Move-Root $game $stage $rel }
        foreach ($rel in $moved) { Move-Root $old $game $rel }
        Assert-State $before (Get-State $game) 'Recovered state'
        throw "Operation rolled back. No previous component was lost. $failure"
    }
    $action = if ($RestoreFrom) { 'Restored' } else { 'Installed' }
    Write-Output "$action and verified $($wanted.files.Count) files in $($wanted.roots.Count) components."
    Write-Output "To undo, use -RestoreFrom `"$txn`". Keep this backup."
} finally {
    $lock.Dispose()
}
