param(
    [string]$Python = 'D:/Tools/Anaconda/envs/Pytorch312/python.exe',
    [Parameter(Mandatory=$true)][string]$Tectonic,
    [string]$ReviewPython = 'C:/Users/Windows/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
)
$ErrorActionPreference='Stop'
$repoRoot=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$paperRoot=Join-Path $repoRoot 'docs/paper/feasible-proxy-drift-20261023'
if (!(Test-Path -LiteralPath $Tectonic -PathType Leaf)) { throw 'Specify the local portable compiler; this script never installs it.' }
Push-Location $repoRoot
try {
    foreach ($script in @('build_evidence.py','make_diagrams.py')) {
        & $Python -I -X utf8 (Join-Path $PSScriptRoot $script)
        if ($LASTEXITCODE -ne 0) { throw "Figure build failed: $script" }
    }
    New-Item -ItemType Directory -Path (Join-Path $paperRoot 'build') -Force | Out-Null
    foreach ($name in @('main','supplement')) {
        & $Tectonic (Join-Path $paperRoot "$name.tex") --outdir (Join-Path $paperRoot 'build') --keep-logs --keep-intermediates
        if ($LASTEXITCODE -ne 0) { throw "TeX compile failed: $name" }
    }
    & $ReviewPython -X utf8 (Join-Path $PSScriptRoot 'render_and_verify.py')
    if ($LASTEXITCODE -ne 0) { throw 'PDF rendering failed' }
} finally { Pop-Location }
