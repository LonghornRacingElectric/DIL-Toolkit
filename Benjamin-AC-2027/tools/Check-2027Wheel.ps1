# Read the AC profile and its most recent session log. No wheel is opened or moved.
[CmdletBinding()]
param(
    [string]$DocumentsRoot = (Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Assetto Corsa')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Read-AcOption([string]$File, [string]$Group, [string]$Key) {
    $path = Join-Path $DocumentsRoot ('cfg\' + $File)
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) { return '' }
    $section = ''
    $value = ''
    foreach ($line in [IO.File]::ReadLines($path)) {
        if ($line -match '^\s*\[([^\]]+)\]') { $section = $Matches[1].Trim() }
        elseif ($section -eq $Group -and $line -match '^\s*([^=;#]+?)\s*=\s*([^;#]*)' -and $Matches[1] -eq $Key) {
            $value = $Matches[2].Trim()
        }
    }
    return $value
}
function Show-AcGain([string]$Name, [string]$Value) {
    if (!$Value) {
        Write-Output "$Name has no saved override."
    } elseif ($Value -match '^[+-]?0*\.?0+$') {
        Write-Warning "$Name is zero. This can mute force feedback."
    } else {
        Write-Output "$Name = $Value"
    }
}
if (!(Test-Path -LiteralPath (Join-Path $DocumentsRoot 'cfg\controls.ini') -PathType Leaf)) {
    throw 'Could not find the active AC profile. Set -DocumentsRoot to the Assetto Corsa documents folder.'
}
$inputMode = Read-AcOption 'controls.ini' 'HEADER' 'INPUT_METHOD'
$device = Read-AcOption 'controls.ini' 'STEER' 'JOY'
Write-Output "Input method = $inputMode"
if ($inputMode -ne 'WHEEL') { Write-Warning 'Select the wheel profile in Content Manager for the rig test.' }
if ($device -match '^\d+$') {
    $name = Read-AcOption 'controls.ini' 'CONTROLLERS' ('CON' + $device)
    Write-Output "Steering device $device = $name"
    if (!$name -or $name -match 'vJoy|virtual|keyboard|gamepad') {
        Write-Warning 'Confirm that the steering axis and feedback output reach the physical wheelbase.'
    }
} else { Write-Warning 'No wheel is assigned to steering in this profile.' }
Show-AcGain 'Global FF gain' (Read-AcOption 'controls.ini' 'STEER' 'FF_GAIN')
Show-AcGain 'Standard ON slot gain' (Read-AcOption 'user_ff.ini' 'lhre_benjamin27_r20' 'VALUE')
Show-AcGain 'Standard OFF slot gain' (Read-AcOption 'user_ff.ini' 'lhre_benjamin27_r20_off' 'VALUE')
$log = Join-Path $DocumentsRoot 'logs\log.txt'
if (Test-Path -LiteralPath $log -PathType Leaf) {
    $text = [IO.File]::ReadAllText($log)
    if ($text -notmatch 'lhre_benjamin27_r20(?:_off)?[\\/]') {
        Write-Warning 'The latest AC log does not identify a 2027 session.'
    } elseif ($text -match 'CreateEffect successful GUID_ConstantForce') {
        Write-Output 'AC logged a successful DirectInput constant force effect.'
    } elseif ($text -match 'CreateEffect failed GUID_ConstantForce') {
        Write-Warning 'AC logged a failed DirectInput constant force effect. Check the device, its driver and the wheel profile.'
    } else { Write-Output 'The log does not confirm a DirectInput constant force effect.' }
}
Write-Output 'Read-only check complete. This does not measure physical wheel torque.'
