# Custom export and inverse solves don't have BobSim Make targets.
[CmdletBinding()]
param([ValidateSet('targets','turns','maneuvers','scenarios','compliance','lane','refinement','rest','contact_targets')] [string]$Study='targets',
 [string[]]$Run=@(), [string]$Workspace=(Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference='Stop'
$bob=(Resolve-Path -LiteralPath (Join-Path $Workspace 'BobDyn\BobSim')).Path
$mf=(Resolve-Path -LiteralPath (Join-Path $Workspace 'analysis_outputs\bobsim_round9_20261129')).Path
$image='sha256:bfbc03acd890b9ecdd082e424699a6072827b44834c2556f3872397d7fe14e52'
if ((docker image inspect --format '{{.Id}}' $image) -ne $image){throw 'BobSim image not present'}
docker run --rm --read-only --network none --tmpfs /tmp -e MPLCONFIGDIR=/tmp/mpl -e PYTHONDONTWRITEBYTECODE=1 -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e "IMAGE_ID=$image" --mount "type=bind,source=$bob,target=/workspace,readonly" --mount "type=bind,source=$mf,target=/evaluator,readonly" --mount "type=bind,source=$PSScriptRoot,target=/study" -w /workspace $image python ("/study/tools/"+$Study+".py") @Run
if ($LASTEXITCODE -ne 0) {throw "BobSim $Study failed"}