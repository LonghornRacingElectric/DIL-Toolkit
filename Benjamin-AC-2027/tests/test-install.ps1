# Exercise the released installer without Steam, game files, CSP, or administrative rights.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Zip)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$base = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$temp = Join-Path $base ('Benjamin test ' + [Guid]::NewGuid().ToString('N'))
$game = Join-Path $temp 'Steam Library\steamapps\common\assettocorsa'
$target = 'content\cars\lhre_benjamin27_r20'
$secondary = $target + '_off'
$track = 'content\tracks\lhre_benjamin27_lab'
$audio = 'apps\lua\Benjamin27Audio'
$unrelated = 'content\cars\lhre_dil\untouched.txt'
function Assert-True($Condition, [string]$Message) { if (!$Condition) { throw $Message } }
function Set-Fixture([string]$Name, [string]$Text) {
    $path = Join-Path $game $Name
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path))
    [IO.File]::WriteAllText($path,$Text)
}
function Invoke-TestInstall([hashtable]$Options, [string]$Fail = '', [string]$Exe = $installer) {
    $caught = ''
    $lines = @()
    try { $lines = @(& $Exe -GameRoot $game @Options) }
    catch { $caught = $_.Exception.Message }
    if ($Fail) {
        Assert-True ($caught -match $Fail) "Expected '$Fail', got '$caught'."
        return
    }
    if ($caught) { throw $caught }
    return $lines
}
function Get-Backup($Lines) {
    $line = @($Lines | Where-Object { $_ -like 'Backup: *' })
    Assert-True ($line.Count -eq 1) 'Expected one backup.'
    return $line[0].Substring(8)
}
function Test-Unrelated {
    Assert-True ([IO.File]::ReadAllText((Join-Path $game $unrelated)) -eq 'preserve') 'Nightwatch changed.'
}
try {
    Expand-Archive -LiteralPath $Zip -DestinationPath $temp
    $folder = @(Get-ChildItem -LiteralPath $temp -Directory)
    Assert-True ($folder.Count -eq 1) 'Expected one ZIP root.'
    $dir = $folder[0].FullName
    $installer = Join-Path $dir 'Install-Benjamin.ps1'
    $payload = Join-Path $dir 'assettocorsa'
    $manifest = Join-Path $dir 'manifest.json'
    $meta = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    $count = @($meta.files.PSObject.Properties).Count
    Assert-True ($count -eq 119) 'Unexpected payload size.'
    Set-Fixture $unrelated 'preserve'
    Set-Fixture 'content\tracks\base\keep.txt' 'keep'
    Invoke-TestInstall @{} 'acs.exe'
    Set-Fixture 'acs.exe' 'fixture'
    Invoke-TestInstall @{} 'Custom Shaders Patch'
    Set-Fixture 'extension\config\general.ini' '[BASIC]'
    Set-Fixture 'extension\internal\lua.zip' 'fixture'
    # Only PE version resources are read. This fixture is never loaded as a DLL.
    $mock = '[assembly: System.Reflection.AssemblyProduct("AC Custom Shaders Patch")]' +
        '[assembly: System.Reflection.AssemblyFileVersion("0.2.11.0")] public class BenjaminCspFixture {}'
    # Windows PowerShell emits native version resources. Add-Type on Core can omit them.
    # Both test hosts still run the installer under their own engine.
    $fixtureScript = Join-Path $temp 'fixture.ps1'
    @(
        'param([string]$Game)'
        ('$source = ''' + $mock + '''')
        'Add-Type -TypeDefinition $source -OutputAssembly (Join-Path $Game "dwrite.dll") -OutputType Library'
    ) | Set-Content -LiteralPath $fixtureScript -Encoding ASCII
    & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $fixtureScript -Game $game
    Assert-True ($LASTEXITCODE -eq 0) 'Could not create test version resources.'
    $product = (Get-Item -LiteralPath (Join-Path $game 'dwrite.dll')).VersionInfo.ProductName
    Assert-True ($product -eq 'AC Custom Shaders Patch') 'CSP fixture has no version resources.'
    Invoke-TestInstall @{CheckOnly=$true} | Out-Null
    Invoke-TestInstall @{VerifyOnly=$true} 'Installed files differ'
    Assert-True (!(Test-Path -LiteralPath (Join-Path $game '.lhre-benjamin27'))) 'Preflight wrote to game.'
    $fresh = Get-Backup (Invoke-TestInstall @{})
    foreach ($rel in @($target,$secondary,$audio,$track)) {
        Assert-True (Test-Path -LiteralPath (Join-Path $game $rel) -PathType Container) "Missing $rel"
    }
    foreach ($file in $meta.files.PSObject.Properties) {
        $got = (Get-FileHash -LiteralPath (Join-Path $game $file.Name) -Algorithm SHA256).Hash
        Assert-True ($got -eq $file.Value) "Invalid $($file.Name)"
    }
    Assert-True ((Invoke-TestInstall @{}) -match 'Already installed') 'Repeat install changed files.'
    Invoke-TestInstall @{VerifyOnly=$true} | Out-Null
    Test-Unrelated
    Write-Output 'PASS prerequisites, dry run, clean install, 119 independent hashes, repeat and verify'
    $standard = Get-Backup (Invoke-TestInstall @{SwapCarSlots=$true;BackupAndReplace=$true})
    Invoke-TestInstall @{SwapCarSlots=$true;VerifyOnly=$true} | Out-Null
    Invoke-TestInstall @{VerifyOnly=$true} 'Installed files differ'
    foreach ($file in @('data\script.lua','data\car.ini','ui\ui_car.json')) {
        $got = (Get-FileHash (Join-Path $game "$target\$file")).Hash
        Assert-True ($got -eq (Get-FileHash (Join-Path $payload "$secondary\$file")).Hash) "Swap failed: $file"
    }
    Invoke-TestInstall @{RestoreFrom=$standard} | Out-Null
    Invoke-TestInstall @{VerifyOnly=$true} | Out-Null
    Write-Output 'PASS swapped car modes, labels, manifest and restore'
    $undo = Get-Backup (Invoke-TestInstall @{RestoreFrom=$fresh})
    foreach ($rel in @($target,$secondary,$audio,$track)) {
        Assert-True (!(Test-Path -LiteralPath (Join-Path $game $rel))) "Fresh rollback left $rel"
    }
    Set-Fixture ($target + '\data\script.lua') 'local edits'
    Set-Fixture ($target + '\skins\my skin\custom.txt') 'keep'
    Set-Fixture ($track + '\old.txt') 'old pad'
    Set-Fixture ($audio + '\old.txt') 'old audio'
    Invoke-TestInstall @{} 'BackupAndReplace'
    $original = Get-Backup (Invoke-TestInstall @{BackupAndReplace=$true})
    Invoke-TestInstall @{VerifyOnly=$true} | Out-Null
    Assert-True (!(Test-Path -LiteralPath (Join-Path $game "$target\skins\my skin"))) 'Mixed version.'
    Invoke-TestInstall @{RestoreFrom=$original} | Out-Null
    Assert-True ([IO.File]::ReadAllText((Join-Path $game "$target\data\script.lua")) -eq 'local edits') 'Old script lost.'
    Assert-True ([IO.File]::ReadAllText((Join-Path $game "$target\skins\my skin\custom.txt")) -eq 'keep') 'Custom skin lost.'
    Assert-True (!(Test-Path -LiteralPath (Join-Path $game $secondary))) 'Extra car after restore.'
    Test-Unrelated
    Write-Output 'PASS undo fresh install, preserve modified car, backup upgrade, exact restore'
    $modified = Join-Path $original 'original\apps\lua\Benjamin27Audio\old.txt'
    [IO.File]::AppendAllText($modified,'changed')
    Invoke-TestInstall @{RestoreFrom=$original} 'Backup failed verification'
    # Force an exception after the first new folder is live. Never alter the release itself.
    $harness = Join-Path $dir 'InjectedTest.ps1'
    $code = [IO.File]::ReadAllText($installer)
    $needle = '$added += $rel'
    Assert-True ($code.Contains($needle)) 'Fault injection location changed.'
    [IO.File]::WriteAllText($harness,$code.Replace($needle,($needle + '; throw "test failure"')))
    Invoke-TestInstall @{BackupAndReplace=$true} 'rolled back' $harness
    Assert-True ([IO.File]::ReadAllText((Join-Path $game "$target\data\script.lua")) -eq 'local edits') 'Rollback failed.'
    Assert-True ([IO.File]::ReadAllText((Join-Path $game "$track\old.txt")) -eq 'old pad') 'Pad lost.'
    Assert-True ([IO.File]::ReadAllText((Join-Path $game "$audio\old.txt")) -eq 'old audio') 'Audio lost.'
    Assert-True (!(Test-Path -LiteralPath (Join-Path $game $secondary))) 'Extra car after rollback.'
    Invoke-TestInstall @{RestoreFrom=$undo} | Out-Null
    Invoke-TestInstall @{VerifyOnly=$true} | Out-Null
    Set-Fixture ($secondary + '\data\script.lua') 'edited OFF car'
    Invoke-TestInstall @{VerifyOnly=$true} 'Installed files differ'
    Invoke-TestInstall @{BackupAndReplace=$true} | Out-Null
    $badFile = Join-Path $payload "$target\data\script.lua"
    $bytes = [IO.File]::ReadAllBytes($badFile)
    [IO.File]::AppendAllText($badFile,'changed')
    Invoke-TestInstall @{BackupAndReplace=$true} 'Release payload failed'
    [IO.File]::WriteAllBytes($badFile,$bytes)
    [IO.File]::WriteAllText((Join-Path $payload 'stray.txt'),'stray')
    Invoke-TestInstall @{} 'Release payload failed'
    [IO.File]::AppendAllText($manifest,' ')
    Invoke-TestInstall @{} 'manifest changed'
    Test-Unrelated
    Write-Output 'PASS damaged backup, injected failure rollback, changed car, tampered payload, stray file and manifest'
} finally {
    $resolve = [IO.Path]::GetFullPath($temp)
    if ([IO.Path]::GetDirectoryName($resolve).TrimEnd('\') -eq $base.TrimEnd('\') -and
        [IO.Path]::GetFileName($resolve) -match '^Benjamin test [0-9a-f]{32}$' -and
        (Test-Path -LiteralPath $resolve)) {
        Remove-Item -LiteralPath $resolve -Recurse -Force
    }
}
