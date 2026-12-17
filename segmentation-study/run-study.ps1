$ErrorActionPreference = 'Stop'
$studyRoot = $PSScriptRoot
$studyPython = Join-Path $studyRoot '../solar-real-data/.venv-train/Scripts/python.exe'
Set-Location -LiteralPath $studyRoot
if (-not (Test-Path -LiteralPath $studyPython)) { throw 'Training environment missing; see RUNBOOK.md.' }
function Invoke-StudyStep {
    param([string[]]$StudyArguments)
    & $studyPython @StudyArguments
    if ($LASTEXITCODE -ne 0) { throw "Study step failed: $StudyArguments" }
}
Invoke-StudyStep -StudyArguments @('acquire.py')
Invoke-StudyStep -StudyArguments @('inspect_archive.py')
Invoke-StudyStep -StudyArguments @('prepare.py')
Invoke-StudyStep -StudyArguments @('acquire_mobile.py')
Invoke-StudyStep -StudyArguments @('acquire_external.py')
Invoke-StudyStep -StudyArguments @('audit_split.py')
Invoke-StudyStep -StudyArguments @('-m','unittest','test_protocol','-v')
Invoke-StudyStep -StudyArguments @('benchmark.py','--epochs','6')
Invoke-StudyStep -StudyArguments @('benchmark.py','--epochs','6','--models','upernet_mobilenetv4','--run','mobile_v1')
Invoke-StudyStep -StudyArguments @('merge_runs.py')
Invoke-StudyStep -StudyArguments @('evaluate_external.py')
Invoke-StudyStep -StudyArguments @('make_example.py')
Invoke-StudyStep -StudyArguments @('figures.py')
Invoke-StudyStep -StudyArguments @('measure_latency.py')
Invoke-StudyStep -StudyArguments @('summarise.py')
Invoke-StudyStep -StudyArguments @('model_card.py')
Invoke-StudyStep -StudyArguments @('freeze_evidence.py')
Write-Output 'Study complete. Read STUDY_REPORT.md and open the local test screen.'
