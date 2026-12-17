param([string]$PythonPath = '')
$ErrorActionPreference = 'Stop'
$studyRoot = $PSScriptRoot
$studyEnv = Join-Path $studyRoot '.venv'
$studyPython = Join-Path $studyEnv 'Scripts/python.exe'
if (-not (Test-Path -LiteralPath $studyPython)) {
    if ($PythonPath) { & $PythonPath -m venv $studyEnv }
    else { & py -3.12 -m venv $studyEnv }
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12 from python.org or pass -PythonPath with its full path.' }
}
& $studyPython -m pip install -r (Join-Path $studyRoot 'requirements-app.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $studyPython -c 'import torch,sklearn,segmentation_models_pytorch,timm,cv2; print("SolarSight dependencies ready")'
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed.' }
Write-Output 'Run start-solarsight.ps1. Training is not required to use the included models.'
