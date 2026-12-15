# No Make target audits the road-normal force passed to the frozen R20 reference.
[CmdletBinding()]
param([ValidateSet('steady','transient','both')][string]$Test='both')
$ErrorActionPreference='Stop'
$base=Split-Path -Parent $PSScriptRoot
$workspace=Split-Path -Parent $base
$bob=(Resolve-Path -LiteralPath (Join-Path $workspace 'BobDyn\BobSim')).Path
$mf=(Resolve-Path -LiteralPath (Join-Path $base 'bobsim_round9_20261129')).Path
$baseline=(Resolve-Path -LiteralPath (Join-Path $base 'benjamin_balance_20261215')).Path
$diagnosis=(Resolve-Path -LiteralPath (Join-Path $base 'benjamin_power_cause_20261215')).Path
$release=(Resolve-Path -LiteralPath (Join-Path $workspace 'Benjamin-AC-2027')).Path
$image=(Get-Content -LiteralPath (Join-Path $release 'inputs\source.json') -Raw | ConvertFrom-Json).image
if ($image -ne 'sha256:bfbc03acd890b9ecdd082e424699a6072827b44834c2556f3872397d7fe14e52' -or (docker image inspect --format '{{.Id}}' $image) -ne $image) {throw 'Check the pinned BobSim image'}
docker run --rm --network none --read-only --tmpfs /tmp -e MPLCONFIGDIR=/tmp/mpl -e PYTHONPATH=/study/tools:/balance:/cause -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e "IMAGE_ID=$image" --mount "type=bind,source=$bob,target=/workspace,readonly" --mount "type=bind,source=$mf,target=/evaluator,readonly" --mount "type=bind,source=$release,target=/study,readonly" --mount "type=bind,source=$baseline,target=/balance,readonly" --mount "type=bind,source=$diagnosis,target=/cause,readonly" --mount "type=bind,source=$PSScriptRoot,target=/audit" -w /workspace $image python -u /audit/physics.py $Test
if ($LASTEXITCODE -ne 0) {throw "BobSim $Test check failed"}
