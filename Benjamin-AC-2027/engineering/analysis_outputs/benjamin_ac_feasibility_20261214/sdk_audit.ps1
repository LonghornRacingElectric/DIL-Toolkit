# Read-only inspection of the stock Kunos example and CSP public SDK.
[CmdletBinding()]
param([string]$Game='C:\Program Files (x86)\Steam\steamapps\common\assettocorsa')
$ErrorActionPreference='Stop'
$base='sdk/dev/content/cars/formula_k/data/'
$entries=[ordered]@{
    'car.ini'='TOTALMASS INERTIA STEER_LOCK STEER_RATIO'
    'suspensions.ini'='WHEELBASE CG_LOCATION FRONT REAR TYPE BASEY TRACK HUB_MASS WBCAR_TOP_FRONT WBTYRE_TOP WBCAR_STEER WBTYRE_STEER SPRING_RATE DAMP_BUMP'
    'tyres.ini'='VERSION RADIUS ANGULAR_INERTIA RATE'
    'aero.ini'='CL_GAIN CD_GAIN'
    'brakes.ini'='MAX_TORQUE FRONT_SHARE'
    'drivetrain.ini'='TYPE FINAL POWER COAST PRELOAD'
}
function Get-ArtifactFingerprint([string]$name) {
    $path=Join-Path $Game $name
    [ordered]@{path=$name; sha256=(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()}
}
$files=foreach($file in $entries.Keys) {
    $item=Get-ArtifactFingerprint ($base+$file)
    $item.fields=[ordered]@{}
    $path=Join-Path $Game $item.path
    foreach($key in ($entries[$file] -split ' ')) {
        $lines=@(Select-String -LiteralPath $path -Pattern ('^\s*'+$key+'\s*='))
        if($lines.Count -lt 1){throw "$file missing $key"}
        $item.fields[$key]=@($lines.LineNumber)
        if($file -eq 'tyres.ini' -and $key -eq 'VERSION') { $item.tyre_version=[int]((($lines[0].Line -split '=')[1] -split ';')[0].Trim()) }
    }
    $item
}
$csp=Get-ArtifactFingerprint 'dwrite.dll'
$csp.version=(Get-Item -LiteralPath (Join-Path $Game 'dwrite.dll')).VersionInfo.FileVersion
$lib=Get-ArtifactFingerprint 'extension/internal/lua-sdk/ac_car_cphys/lib.lua'
$lib.symbols=[ordered]@{}
$lua=Join-Path $Game $lib.path
foreach($key in 'accessCarPhysics addHubForce2 addTorque getWheelsInertia addWheelsFeedbackTorque overrideSpecificValue overrideBrakesTorque overrideEngineTorque' -split ' '){
    $line=Select-String -LiteralPath $lua -Pattern ('^function ac\.'+$key+'\(')
    if(-not $line){throw "missing $key"}
    $lib.symbols[$key]=$line.LineNumber
}
$fl=Select-String -LiteralPath $lua -Pattern '^\s*ForcelessTyres = 10001'
$nd=Select-String -LiteralPath $lua -SimpleMatch -Pattern 'does not have any effect with non-driven wheels'
if(-not $fl -or -not $nd){throw "Check API semantics before comparing versions"}
$lib.symbols.ForcelessTyres=$fl.LineNumber
$lib.symbols.addFeedbackTorque_non_driven_caution=$nd.LineNumber
$start=(Select-String -LiteralPath $lua -SimpleMatch -Pattern '---@class ac.StateCphysWheel :').LineNumber
$end=(Select-String -LiteralPath $lua -SimpleMatch -Pattern '---@class ac.StateCphysCar :').LineNumber
$lib.wheel=[ordered]@{}
foreach($key in 'angularSpeed slipAngle slipRatio load fx fy mz transform velocity contactPoint contactNormal finalForceMult finalForceOffset' -split ' '){
    $line=Select-String -LiteralPath $lua -Pattern ('^---@field '+$key+' ') | Where-Object {$_.LineNumber -gt $start -and $_.LineNumber -lt $end}
    if(-not $line){throw "missing $key"}
    $lib.wheel[$key]=$line.LineNumber
}
$out=Join-Path $PSScriptRoot 'results'
[void][IO.Directory]::CreateDirectory($out)
$res=[ordered]@{scope='Kunos stock SDK and CSP definitions only. No installed car data or profiles. Symbols are not proof of runtime semantics.';stock_example=$files;patch=$csp;physics_api=$lib}
[IO.File]::WriteAllText((Join-Path $out 'sdk.json'),($res|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
$csp
$lib.symbols
