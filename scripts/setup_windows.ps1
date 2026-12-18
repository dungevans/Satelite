$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.11 --version *> $null
    if ($LASTEXITCODE -eq 0) { & py -3.11 -m venv .venv }
    else { & python -m venv .venv }
} else {
    & python -m venv .venv
}
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -e ".[dev,plots]"
& $python -m pytest -q
Write-Host 'Environment ready. Run:'
Write-Host "$python -m leo_graph_rl.smoke"
