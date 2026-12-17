$ErrorActionPreference = 'Stop'
$studyRoot = $PSScriptRoot
$studyPython = Join-Path $studyRoot '../solar-real-data/.venv-train/Scripts/python.exe'
Set-Location -LiteralPath $studyRoot
function Invoke-AdaptationStep {
    param([string[]]$StudyArguments)
    & $studyPython @StudyArguments
    if ($LASTEXITCODE -ne 0) { throw "Adaptation step failed: $StudyArguments" }
}
Invoke-AdaptationStep -StudyArguments @('acquire_adaptation.py')
Invoke-AdaptationStep -StudyArguments @('adapt.py')
Invoke-AdaptationStep -StudyArguments @('adapt_report.py')
Invoke-AdaptationStep -StudyArguments @('model_card.py')
Invoke-AdaptationStep -StudyArguments @('freeze_evidence.py')
