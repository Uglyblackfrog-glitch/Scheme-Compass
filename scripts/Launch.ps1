param(
    [switch]$NoBrowser,
    [ValidateRange(1024,65535)][int]$Port = 8020,
    [ValidateRange(1024,65535)][int]$ModelPort = 8767
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$workspaceRuntime = [IO.Path]::GetFullPath((Join-Path $root '../../work/viva-runtime'))
$runtime = if (Test-Path (Join-Path $workspaceRuntime 'uv.exe')) {
    $workspaceRuntime
} else {
    Join-Path $root '.runtime'
}
New-Item -ItemType Directory -Force $runtime | Out-Null
$uv = Join-Path $runtime 'uv.exe'
$python = Join-Path $runtime 'venv/Scripts/python.exe'
$requirements = Join-Path $root 'requirements.txt'
$stamp = Join-Path $runtime 'requirements.sha256'
$hash = (Get-FileHash -LiteralPath $requirements).Hash
$env:UV_PYTHON_INSTALL_DIR = Join-Path $runtime 'python'
$env:UV_CACHE_DIR = Join-Path $runtime 'uv-cache'
$env:PYTHONDONTWRITEBYTECODE = '1'
if (!(Test-Path -LiteralPath $uv)) {
    Write-Host 'Downloading the Python environment manager...'
    $archive = Join-Path $runtime 'uv.zip'
    $uvUrl = 'https://github.com/astral-sh/uv/releases/download/0.9.26/uv-x86_64-pc-windows-msvc.zip'
    & curl.exe -fL --retry 2 --connect-timeout 15 --max-time 180 --output $archive $uvUrl
    if ($LASTEXITCODE) { throw 'Download failed.' }
    if ((Get-FileHash -LiteralPath $archive).Hash -ne 'eb02fd95d8e0eed462b4a67ecdd320d865b38c560bffcda9a0b87ec944bdf036') {
        throw 'Environment manager checksum mismatch.'
    }
    Expand-Archive -LiteralPath $archive -DestinationPath $runtime -Force
}
if (!(Test-Path -LiteralPath $python)) {
    Write-Host 'Setting up Python...'
    & $uv venv --managed-python --python 3.12 (Join-Path $runtime 'venv')
    if ($LASTEXITCODE) { throw 'Python setup failed.' }
}
if (!(Test-Path -LiteralPath $stamp) -or (Get-Content -Raw -LiteralPath $stamp).Trim() -ne $hash) {
    Write-Host 'Installing FastAPI, FastEmbed and sqlite-vec...'
    & $uv pip install --quiet --python $python -r $requirements
    if ($LASTEXITCODE) { throw 'Dependency setup failed.' }
    Set-Content -LiteralPath $stamp -Value $hash -Encoding ASCII
}
$argsForLauncher = @((Join-Path $PSScriptRoot 'launch.py'), $runtime, '--port', $Port, '--model-port', $ModelPort)
if ($NoBrowser) { $argsForLauncher += '--no-browser' }
& $python @argsForLauncher
exit $LASTEXITCODE

