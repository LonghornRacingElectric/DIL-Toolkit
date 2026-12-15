# Rescore saved records without launching AC. Run from the workspace version of this study.
[CmdletBinding()]
param([switch]$SkipBrowserTest)
$ErrorActionPreference='Stop'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$env:BB_STUDY=$PSScriptRoot
$workspace=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$env:BB_WK=Join-Path $workspace 'Benjamin-AC-2027'
$env:BB_TMP=Join-Path $workspace 'tmp\benjamin-balance-20261215'
function Invoke-BalanceStep {
    param([string]$Step)
    python (Join-Path $PSScriptRoot ($Step+'.py'))
    if ($LASTEXITCODE -ne 0) { throw "Step failed in $Step" }
}
foreach ($step in 'steady','relative','circles','compare','actions','rotation','moments','pulse','controls') {
    Invoke-BalanceStep $step
}
& (Join-Path $PSScriptRoot 'Run-Bob.ps1') -Study capacity
foreach ($step in 'audit','make_report') { Invoke-BalanceStep $step }
if (-not $SkipBrowserTest) { Invoke-BalanceStep 'test_report' }
