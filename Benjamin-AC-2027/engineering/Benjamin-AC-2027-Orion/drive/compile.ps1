# Build the local, offline capture helper outside the drive package.
param([Parameter(Mandatory=$true)][string]$Target)
$ErrorActionPreference='Stop'
$vs= & "$([Environment]::GetFolderPath('ProgramFilesX86'))\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
Import-Module -Name (Join-Path $vs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
$source=Join-Path $PSScriptRoot 'capture.cpp'
if (!(Test-Path $Target)) {New-Item -Path $Target -ItemType Directory | Out-Null}
Push-Location -LiteralPath $Target
try {
    & cl.exe /nologo /std:c++17 /O2 /EHsc /LD /D_CRT_SECURE_NO_WARNINGS $source /Fe:B27Record.dll /link d3d11.lib ole32.lib mmdevapi.lib
    if ($LASTEXITCODE -ne 0) {throw 'Failed to build the local capture helper'}
} finally {Pop-Location}
