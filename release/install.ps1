#requires -Version 5.1
[CmdletBinding()]
param([string]$AssettoRoot)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Test-GameRoot([string]$Path) {
    (Test-Path -LiteralPath (Join-Path $Path 'acs.exe') -PathType Leaf) -and
        (Test-Path -LiteralPath (Join-Path $Path 'content/cars') -PathType Container)
}

function Find-Game {
    $steamRoots = @(
        (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty SteamPath -ErrorAction SilentlyContinue)
        (Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty InstallPath -ErrorAction SilentlyContinue)
        (Join-Path ${env:ProgramFiles(x86)} 'Steam')
    ) | Where-Object { $_ } | Select-Object -Unique
    $libraries = foreach ($steam in $steamRoots) {
        $steam
        $vdf = Join-Path $steam 'steamapps/libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf -PathType Leaf) {
            foreach ($line in [IO.File]::ReadLines($vdf)) {
                if ($line -match '^\s*"(?:path|\d+)"\s+"([^"]+)"') {
                    $matches[1].Replace('\\','\')
                }
            }
        }
    }
    $games = @(foreach ($library in $libraries) {
        $game = Join-Path $library 'steamapps/common/assettocorsa'
        if (Test-GameRoot $game) { (Get-Item -LiteralPath $game).FullName }
    })
    $games = @($games | Sort-Object -Unique)
    if ($games.Count -ne 1) {
        throw "Found $($games.Count) Assetto Corsa installs [$($games -join ', ')]. Supply -AssettoRoot."
    }
    $games[0]
}

function Assert-Plain([string]$Path) {
    if (([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        throw "Unexpected filesystem link at $Path"
    }
}

function Get-TreeFiles([string]$Root) {
    Assert-Plain $Root
    foreach ($entry in [IO.Directory]::EnumerateFileSystemEntries($Root)) {
        Assert-Plain $entry
        if ([IO.Directory]::Exists($entry)) { Get-TreeFiles $entry } else { $entry }
    }
}

function Test-Car([string]$Root, [hashtable]$Hashes) {
    if (-not [IO.Directory]::Exists($Root)) { return $false }
    $files = @(Get-TreeFiles $Root)
    if ($files.Count -ne $Hashes.Count) { return $false }
    foreach ($file in $files) {
        $relative = $file.Substring($Root.Length + 1).Replace('\','/')
        if (-not $Hashes.ContainsKey($relative)) { return $false }
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $Hashes[$relative]) { return $false }
    }
    return $true
}

if (-not $AssettoRoot) { $AssettoRoot = Find-Game }
if (-not (Test-GameRoot $AssettoRoot)) { throw "Expected acs.exe and content/cars under $AssettoRoot" }
$game = (Get-Item -LiteralPath $AssettoRoot).FullName
$cars = Join-Path $game 'content/cars'
$dest = Join-Path $cars 'lhre_dil'
$source = Join-Path $PSScriptRoot 'content/cars/lhre_dil'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw | ConvertFrom-Json
if ($manifest.car_id -cne 'lhre_dil' -or $manifest.schema -ne 1) { throw 'Unrecognized release manifest.' }
$expected = @{}
foreach ($entry in $manifest.files.PSObject.Properties) { $expected.Add($entry.Name,$entry.Value) }
if (-not $expected.ContainsKey('data/tyres.ini') -or -not (Test-Car $source $expected)) {
    throw 'Release files failed SHA-256 verification. Extract the team ZIP again.'
}
if (Get-Process -Name acs,acs_x86 -ErrorAction SilentlyContinue) { throw 'Close the running Assetto Corsa driving session and retry.' }
$state = Join-Path $game '.lhre-dil'
$backups = Join-Path $state 'backups'
foreach ($path in @((Join-Path $game 'content'),$cars,$state,$backups,$dest)) {
    if (Test-Path -LiteralPath $path) { Assert-Plain $path }
}
[void][IO.Directory]::CreateDirectory($backups)
$lockPath = Join-Path $state 'install.lock'
if (Test-Path -LiteralPath $lockPath) { Assert-Plain $lockPath }
$lock = [IO.File]::Open($lockPath,'OpenOrCreate','ReadWrite','None')
try {
    if (Test-Car $dest $expected) {
        Write-Output "Already installed and verified LHRe DIL v$($manifest.version) at $dest"
        return
    }
    $id = [guid]::NewGuid().ToString('N')
    $stage = Join-Path $state "stage-$id"
    Copy-Item -LiteralPath $source -Destination $stage -Recurse
    if (-not (Test-Car $stage $expected)) { throw "Staging verification failed at $stage" }
    $backup = $null
    if ([IO.Directory]::Exists($dest)) {
        $backup = Join-Path $backups ("lhre_dil-{0}-{1}" -f (Get-Date -Format 'yyyyMMdd-HHmmss'),$id)
        [IO.Directory]::Move($dest,$backup)
        Write-Output "Previous car backed up to $backup"
    }
    try { [IO.Directory]::Move($stage,$dest) }
    catch {
        if ($backup -and -not [IO.Directory]::Exists($dest)) { [IO.Directory]::Move($backup,$dest) }
        throw
    }
    Write-Output "Installed and verified LHRe DIL v$($manifest.version) at $dest"
} finally { $lock.Dispose() }
