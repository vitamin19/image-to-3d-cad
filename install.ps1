$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = if ($env:CAD_VENV_DIR) { $env:CAD_VENV_DIR } else { Join-Path $ScriptDir ".venv" }

Write-Host "[1/3] Creating Python virtual environment at: $VenvDir"
python -m venv $VenvDir

Write-Host "[2/3] Installing Python dependencies..."
& "$VenvDir\Scripts\python.exe" -m pip install --upgrade pip
& "$VenvDir\Scripts\pip.exe" install -r (Join-Path $ScriptDir "requirements.txt")

Write-Host "[3/3] Verifying CLI..."
& "$VenvDir\Scripts\python.exe" (Join-Path $ScriptDir "scripts\mesh_to_cad.py") --help | Out-Null

Write-Host "Setup complete! Activate with: $VenvDir\Scripts\Activate.ps1"
