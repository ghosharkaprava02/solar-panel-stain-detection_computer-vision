param([int]$Port = 4180, [string]$PythonPath = '')
$ErrorActionPreference = 'Stop'
$studyRoot = $PSScriptRoot
if ($PythonPath) { $studyPython = $PythonPath }
elseif (Test-Path -LiteralPath (Join-Path $studyRoot '.venv/Scripts/python.exe')) { $studyPython = Join-Path $studyRoot '.venv/Scripts/python.exe' }
elseif (Test-Path -LiteralPath (Join-Path $studyRoot '../solar-real-data/.venv-train/Scripts/python.exe')) { $studyPython = Join-Path $studyRoot '../solar-real-data/.venv-train/Scripts/python.exe' }
else { throw 'Run setup-solarsight.ps1 with Python 3.12 first. No Anaconda is needed.' }
Write-Output "Open http://127.0.0.1:$Port in your browser. Press Ctrl+C here to stop."
& $studyPython (Join-Path $studyRoot 'serve.py') --port $Port
if ($LASTEXITCODE -ne 0) { throw 'SolarSight stopped with an error. See the message above.' }
