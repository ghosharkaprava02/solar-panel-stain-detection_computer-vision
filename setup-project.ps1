$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
& py -3.12 (Join-Path $projectRoot 'restore_repository_artifacts.py')
if ($LASTEXITCODE -ne 0) { throw 'Model restoration failed. Install Python 3.12 and clone the complete repository.' }
& (Join-Path $projectRoot 'segmentation-study/setup-solarsight.ps1')
if ($LASTEXITCODE -ne 0) { throw 'Dependency setup failed.' }
Write-Output 'Start segmentation-study/start-solarsight.ps1 and open http://127.0.0.1:4180'
