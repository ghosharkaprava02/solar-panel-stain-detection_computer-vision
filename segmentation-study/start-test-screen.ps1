$ErrorActionPreference = 'Stop'
$studyRoot = $PSScriptRoot
$studyPython = Join-Path $studyRoot '../solar-real-data/.venv-train/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $studyPython)) { throw 'The project training environment is missing. See RUNBOOK.md.' }
Set-Location -LiteralPath $studyRoot
& $studyPython serve.py --port 4180
