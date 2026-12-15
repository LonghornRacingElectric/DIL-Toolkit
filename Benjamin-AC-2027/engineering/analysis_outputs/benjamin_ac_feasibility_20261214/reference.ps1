# No BobSim Make target exports this wheel-force benchmark.
[CmdletBinding()]
param([string]$Workspace,[string]$Image='bobdyn/bobsim:latest')
$ErrorActionPreference='Stop'
if (-not $Workspace) { $Workspace=Split-Path -Parent (Split-Path -Parent $PSScriptRoot) }
$Bob=(Resolve-Path -LiteralPath (Join-Path $Workspace 'BobDyn\BobSim')).Path
$EvalDir=(Resolve-Path -LiteralPath (Join-Path $Workspace 'analysis_outputs\bobsim_round9_20261129')).Path
$RF=(Resolve-Path -LiteralPath (Join-Path $Workspace 'DIL-Toolkit\rfactor1')).Path
$ImageID = docker image inspect --format '{{.Id}}' $Image
if ($LASTEXITCODE -ne 0 -or $ImageID -ne 'sha256:bfbc03acd890b9ecdd082e424699a6072827b44834c2556f3872397d7fe14e52') {throw "Unexpected image $ImageID"}
docker run --rm --network none --read-only --tmpfs /tmp -e PYTHONDONTWRITEBYTECODE=1 -e "IMAGE_ID=$ImageID" --mount "type=bind,source=$Bob,target=/workspace,readonly" --mount "type=bind,source=$EvalDir,target=/evaluator,readonly" --mount "type=bind,source=$RF,target=/rf,readonly" --mount "type=bind,source=$PSScriptRoot,target=/work" -w /workspace $Image python /work/reference.py
if ($LASTEXITCODE -ne 0) { throw 'Reference evaluation failed' }
