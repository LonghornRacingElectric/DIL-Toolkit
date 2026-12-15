# Uses the archived AC data. No install, game launch or writes to source trees.
[CmdletBinding()]
param([switch]$UseSavedStates,[switch]$SkipBrowserCheck)
$ErrorActionPreference='Stop'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$workspace=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$env:BB_WK=Join-Path $workspace 'Benjamin-AC-2027'
$env:PYTHONPATH=(Join-Path $workspace 'tmp\benjamin27-ac-lab\qa-deps')+';'+$env:PYTHONPATH
function Invoke-VerticalAudit {
    param([string]$Step,[string[]]$Options=@())
    python (Join-Path $PSScriptRoot ($Step+'.py')) @Options
    if ($LASTEXITCODE -ne 0) {throw "Vertical force audit failed at $Step"}
}
Invoke-VerticalAudit -Step verify -Options @('--inputs')
if (-not $UseSavedStates) { & (Join-Path $PSScriptRoot 'Run-Physics.ps1') -Test both }
foreach ($step in 'measure','transfer','roll_check','verify','report') { Invoke-VerticalAudit -Step $step }
if (-not $SkipBrowserCheck) { Invoke-VerticalAudit -Step test_report }
