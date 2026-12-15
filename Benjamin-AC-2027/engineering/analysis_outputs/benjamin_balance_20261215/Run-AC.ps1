# Run in a fresh study folder to make a new set of recordings. Existing raw captures are read-only.
# The default action checks the release without opening the simulator. The script never attaches to a player's session.
[CmdletBinding()]
param(
    [ValidateSet('Check','Inputs','Steady','Circles','Controls','All','Restore')]
    [string]$Group='Check',
    [string]$Game='C:\Program Files (x86)\Steam\steamapps\common\assettocorsa',
    [string]$Profile=(Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Assetto Corsa'),
    [string]$Workspace=(Split-Path -Parent (Split-Path -Parent $PSScriptRoot)),
    [string]$PrivateBackup=''
)
$ErrorActionPreference='Stop'
$env:BB_STUDY=$PSScriptRoot
$env:BB_AC=(Resolve-Path -LiteralPath $Game).Path
$env:BB_DOC=(Resolve-Path -LiteralPath $Profile).Path
$env:BB_WK=(Resolve-Path -LiteralPath (Join-Path $Workspace 'Benjamin-AC-2027')).Path
if ([string]::IsNullOrWhiteSpace($PrivateBackup)) { $PrivateBackup=Join-Path $Workspace 'tmp\benjamin-balance-20261215' }
$env:BB_TMP=[IO.Path]::GetFullPath($PrivateBackup)
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
if ($env:BB_TMP.StartsWith($env:BB_STUDY,[StringComparison]::OrdinalIgnoreCase)) { throw 'Keep private session backups outside the shareable results' }
function Invoke-BalanceCapture {
    param([string]$Script,[string[]]$Options)
    python (Join-Path $PSScriptRoot $Script) @Options
    if ($LASTEXITCODE -ne 0) { throw "Failed to execute $Script $Options. Check the session log and private backup folder." }
}
if ($Group -eq 'Restore') { Invoke-BalanceCapture 'ac_lab.py' @('restore'); return }
Invoke-BalanceCapture 'ac_lab.py' @('check')
if ($Group -in 'Steady','All') { Invoke-BalanceCapture 'ac_lab.py' @('curve16','curve10','curve22') }
if ($Group -in 'Inputs','All') { Invoke-BalanceCapture 'ac_lab.py' @('input','long') }
if ($Group -in 'Circles','All') {
    foreach ($series in 'pilot','confirm','adjust') {
        Invoke-BalanceCapture 'circles.py' @($series)
    }
    Invoke-BalanceCapture 'circles.py' @()
}
if ($Group -in 'Controls','All') {
    Invoke-BalanceCapture 'ac_lab.py' @('repeat','verify1','verify2','mirror','mirrorhold','reversehold','off','offhold')
}
