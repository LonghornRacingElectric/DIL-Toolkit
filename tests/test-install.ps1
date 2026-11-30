#requires -Version 5.1
param([Parameter(Mandatory)][string]$Zip)
$ErrorActionPreference = 'Stop'
$archive = (Get-Item -LiteralPath $Zip).FullName
$tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')
$testDir = Join-Path $tempRoot ("lhre-release-test-" + [guid]::NewGuid().ToString('N'))
$game = Join-Path $testDir 'Steam Library/steamapps/common/assettocorsa'
$car = Join-Path $game 'content/cars/lhre_dil'
$expanded = Join-Path $testDir 'expanded'
$donor = Join-Path $game 'content/cars/madformulateam_mftc3'
function Install-TestCar([string]$Target) {
    $ErrorActionPreference = 'Continue'
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $expanded 'install.ps1') -AssettoRoot $Target 2>&1 | Out-String
}
try {
    [void][IO.Directory]::CreateDirectory($donor)
    [IO.File]::WriteAllText((Join-Path $donor 'sentinel'),'preserve')
    [IO.File]::WriteAllText((Join-Path $game 'acs.exe'),'test fixture')
    Expand-Archive -LiteralPath $archive -DestinationPath $expanded
    $manifest = Get-Content -LiteralPath (Join-Path $expanded 'manifest.json') -Raw | ConvertFrom-Json
    $sidecar = Join-Path (Split-Path $archive) "Install-LHRe-DIL-v$($manifest.version).md"
    if ((Get-Content -LiteralPath $sidecar -Raw) -notmatch (Get-FileHash -LiteralPath $archive).Hash) {
        throw 'Sidecar ZIP checksum mismatch'
    }
    $result = Install-TestCar $game
    if ($LASTEXITCODE -or $result -notmatch 'Installed and verified') { throw "Clean install failed: $result" }
    foreach ($file in $manifest.files.PSObject.Properties) {
        if ((Get-FileHash -LiteralPath (Join-Path $car $file.Name)).Hash -ne $file.Value) { throw "File mismatch: $($file.Name)" }
    }
    $nodes = Join-Path $car 'data/proview_nodes.ini'
    [IO.File]::WriteAllLines($nodes, [IO.File]::ReadAllLines($nodes))
    $result = Install-TestCar $game
    if ($LASTEXITCODE -or $result -notmatch 'Already installed') { throw "Repeat install after AC rewrites proview_nodes.ini failed: $result" }
    [IO.File]::WriteAllText((Join-Path $car 'data.acd'),'old local physics')
    $result = Install-TestCar $game
    if ($LASTEXITCODE -or $result -notmatch 'backed up' -or (Test-Path -LiteralPath (Join-Path $car 'data.acd'))) { throw "Upgrade failed: $result" }
    $backup = @(Get-ChildItem -LiteralPath (Join-Path $game '.lhre-dil/backups') -Directory)
    if ($backup.Count -ne 1 -or [IO.File]::ReadAllText((Join-Path $backup[0].FullName 'data.acd')) -ne 'old local physics') { throw 'Backup failed' }
    $tire = Join-Path $car 'data/tyres.ini'
    $original = (Get-FileHash -LiteralPath $tire).Hash
    [IO.File]::AppendAllText((Join-Path $expanded 'content/cars/lhre_dil/data/tyres.ini'),'changed')
    $result = Install-TestCar $game
    if (-not $LASTEXITCODE -or $result -notmatch 'failed SHA-256 verification' -or (Get-FileHash -LiteralPath $tire).Hash -ne $original) { throw "Damaged package check failed: $result" }
    if ([IO.File]::ReadAllText((Join-Path $donor 'sentinel')) -ne 'preserve') { throw 'Donor was changed' }
    Write-Output 'PASS: sidecar checksum, clean install, installed hashes, repeat install, upgrade, backup, donor preservation and damaged package rejection'
} finally {
    $full = [IO.Path]::GetFullPath($testDir)
    if ([IO.Path]::GetDirectoryName($full) -eq $tempRoot -and [IO.Path]::GetFileName($full) -match '^lhre-release-test-[a-f0-9]{32}$' -and [IO.Directory]::Exists($full)) {
        Remove-Item -LiteralPath $full -Recurse -Force
    }
}
