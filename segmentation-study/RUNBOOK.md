# SolarSight: execution and research reproduction

## Inference, no training required

On the existing workspace, run `./start-solarsight.ps1` from this folder. On a new Windows computer install Python 3.12, then run `./setup-solarsight.ps1` once and the start script. Alternatively use these commands directly (no execution-policy change or Anaconda):

```powershell
py -3.12 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-app.txt
./.venv/Scripts/python.exe serve.py --port 4180
```

The supplied checkpoints support offline inference after dependency installation. Open http://127.0.0.1:4180 . USER_GUIDE.md explains both modes, results and limits. Current workspace CLI:

```powershell
& ../solar-real-data/.venv-train/Scripts/python.exe predict.py --image YOUR_IMAGE.jpg --mode image --out runs/my-photo
& ../solar-real-data/.venv-train/Scripts/python.exe predict.py --image YOUR_IMAGE.jpg --mode four_points --corners '[[0.1,0.1],[0.9,0.1],[0.9,0.9],[0.1,0.9]]' --out runs/my-panel
```

Replace the four coordinates with the actual outer corners. `--profile sensitive` is optional. `--panel-crop` remains a legacy alias for crop mode. The old heuristic `--mode auto` is retained for compatibility, is not used in the default UI and has no independently validated panel-boundary accuracy.

## Restore public data

The compact submission supplies manifests and only a few demonstration/verification images. To train or evaluate the full cohorts, use a separate copy, install `requirements.lock.txt` with `--extra-index-url https://download.pytorch.org/whl/cpu`, then run `restore_frozen_data.py`. It downloads the pinned archive and publisher images, verifies SHA-256 and writes only within the study folder. Internet, disk space and public-source availability are needed. Restoring files does not change the splits. An existing manifest does not imply all image files are present.

The original archive hash and split fingerprint are in DATA_REGISTER.md. Full training uses existing author masks; public dirty image labels never become positive pixel masks. Capture-date/family separation is enforced, but panel/site independence is unverified.

## Reproduce the study

Preserve the submitted runs. A fresh experiment should use another project copy, archive that copy's original run outputs, and use separate run directories rather than overwrite the evidence. The following is the recorded stage order; substitute the chosen Python executable. Existing completed-result guards deliberately skip already completed stages.

1. `acquire.py`, `inspect_archive.py`, `prepare.py`: original authors' archive and frozen source pairs. `restore_frozen_data.py` is the path-preserving alternative when the frozen manifests are already supplied.
2. `acquire_mobile.py`, `check_models.py`: public pretrained encoder acquisition and finite output verification. Pretraining must never silently fall back to random weights.
3. `audit_split.py` and `python -m unittest test_protocol test_geometry -v`.
4. `benchmark.py --epochs 6`: U-Net, SegFormer and ConvNeXt V2 core study. `benchmark.py --epochs 6 --models upernet_mobilenetv4 --run mobile_v1`; then `merge_runs.py`. U-Net selection remains validation-only. Different deterministic loader sequences and one seed limit ranking claims.
5. `acquire_external.py`, `evaluate_external.py`: initial 25-clean/25-dirty diagnostic. This cohort later informs development and is no longer a pristine holdout.
6. `acquire_adaptation.py`, `adapt.py`, `adapt_report.py`: three-epoch clean-negative extension. No accepted candidate; baseline retained, fresh N=100 test balanced accuracy 50%.
7. `acquire_improvement.py`, `improve.py`: four-epoch procedural dust/weak-real-positive extension and resolution tests. None passes validation guards; no candidate is activated.
8. `train_pixel_model.py`: histogram gradient-boosted pixel component. Rejected as a standalone profile; its trained component remains available for the separately guarded refinement.
9. `acquire_gate.py`, `train_screening.py`: filtered publisher corpus, frozen MobileNetV4 embeddings, train-only scaler/logistic fit, validation selection and complete-system test. Accepted. Preserve gate-protocol.json and prior-test-use history.
10. `refine_mask.py`: fixed screening head, validation-only blend/threshold search. Accepted as optional Sensitive. Balanced remains the coverage default. Preserve refinement-protocol.json.
11. `verify_deployed.py`: actual native-image prediction on the same publisher test, no retuning. `submission_figures.py` generates scientific figures. `build_submission_report.py` needs ReportLab and pypdf in a document environment and writes the PDF plus editable report source.

Model-selection configurations are frozen in protocol JSON. Do not tune on a random demonstration photo or retitle earlier test results as new independent evidence. Four benchmark checkpoints and per-image metrics are under runs/pilot_v2. Negative trials, image-label results and sensitive tradeoffs remain separate from the matched four-model benchmark.

## Functional checks

Use the project Python environment, from this folder:

```powershell
python -m unittest test_protocol test_geometry -v
node --test test-request.mjs test-canvas-geometry.mjs
# With serve.py running:
python -m unittest test_assessment_api -v
python smoke_app.py
python test_idle_connection.py
```

Replace `python` with the virtual-environment executable if it is not on PATH. API tests support `SOLARSIGHT_TEST_URL` for a second server port. Native deployment audit requires restored publisher photographs. Package checksums are in PACKAGE_MANIFEST.json; package-validation logs record actual execution against the extracted application copy. A test passing is evidence of the checked function, not proof of real stain-area accuracy.

## Coverage-validation extension — 11 December 2026

Use COVERAGE_VALIDATION_RUNBOOK.md for the new no-new-annotation acquisition, rendering, guarded training, publication-reference scoring, microscopy comparison, diagnostic checks and report generation. New unit suite: `python -m unittest test_coverage_validation -v` (seven methods). Live assessment API suite now has nine methods. The website runs orientation checks automatically; CLI opt-in is `--check-stability`. The new dated package preserves the earlier archive; it adds source files needed for both publication demos and microscopy reproduction.

## Existing-mask real-image extension - 14 December 2026

Read desolar-protocol.json and soilingnet-protocol.json. Restore through acquire_soilingnet.py/prepare_soilingnet.py and acquire_desolar.py/inspect_desolar.py/prepare_desolar.py. Train with train_soilingnet.py --train-only and train_desolar.py --train-only; then rerun each without that flag to score its test after validation lock. Completed results are preserved. All target model variants, histories, native per-case scores and guards are retained in runs/desolar_v1; auxiliary study in runs/soilingnet_v1. Data-dependent science tests require restored data. Wall-clock training times include an observed host interruption and must not be used as fair CPU speed comparisons.

New science suites: python -m unittest test_soilingnet test_desolar -v. With the server running: python -m unittest test_assessment_api test_uav_api -v. CLI prediction: python predict.py --image YOUR_PANEL.png --mode image --profile uav --check-stability --out runs/my-uav-photo. The UAV option requires a completed eligible checkpoint and its selection/result files.
