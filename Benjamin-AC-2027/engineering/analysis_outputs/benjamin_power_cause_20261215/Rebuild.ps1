# Rescore the saved diagnostic study. This does not start Assetto Corsa.
[CmdletBinding()]
param([switch]$SkipBrowserTest)
$ErrorActionPreference='Stop'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$workspace=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$env:BB_WK=Join-Path $workspace 'Benjamin-AC-2027'
$env:BB_TMP=Join-Path $workspace 'tmp\benjamin-power-cause-20261215'
$env:BB_DOC=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Assetto Corsa'
$env:PYTHONPATH=(Join-Path $workspace 'tmp\benjamin27-ac-lab\qa-deps')+';'+(Join-Path $workspace 'tmp\benjamin-ac-feasibility\deps')+';'+$env:PYTHONPATH
function Invoke-PowerStudy {
    param([string]$Step,[string[]]$Options=@())
    python (Join-Path $PSScriptRoot ($Step+'.py')) @Options
    if ($LASTEXITCODE -ne 0) {throw "Diagnostic step failed in $Step"}
}
Invoke-PowerStudy -Step verify_power -Options @('--inputs')
foreach ($step in 'diagnose','loads','sensitivity','budget','drivecheck','replay_lsd') {
    Invoke-PowerStudy -Step $step
}
foreach ($step in 'tyrebench','lsdbench') {
    & (Join-Path $PSScriptRoot 'Run-Diagnostic.ps1') -Study $step
}
Invoke-PowerStudy -Step verify_power
Invoke-PowerStudy -Step make_diagnosis
if (-not $SkipBrowserTest) {
    Invoke-PowerStudy -Step test_diagnosis
}
