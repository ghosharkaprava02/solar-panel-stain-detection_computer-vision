# Reproducing the recorded research

## Repository and models

Repository: https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision

Clone the complete repository. Run `py -3.12 restore_repository_artifacts.py` from its root to reconstruct every retained checkpoint, or add `--app-only` for the two deployed neural profiles and screening encoder. Every part and reconstructed model is SHA-256 checked against `MODEL_ARTIFACTS.json`; model bytes and predictions are unchanged. The small joblib heads and complete result/selection JSONs are already under `segmentation-study/runs/`.

## Inference

Run `setup-project.ps1`, then `segmentation-study/start-solarsight.ps1`. Setup installs application requirements, not the entire experimental environment. Browse to http://127.0.0.1:4180 and upload an image. The default denominator is the entire photograph. Optional four corners select one flat panel. Real UAV research is a separate profile. An upload has no invented reference percentage.

## Restore original public data

Original photographs/masks are deliberately excluded from this public snapshot. Acquisition uses the original authors' public endpoints, not manual annotation or a new split.

From `segmentation-study`, install the research requirements in an isolated environment with `python -m pip install -r requirements.lock.txt --extra-index-url https://download.pytorch.org/whl/cpu`. Then:

```powershell
python restore_frozen_data.py
python acquire_soilingnet.py
python prepare_soilingnet.py
python acquire_desolar.py
python inspect_desolar.py
python prepare_desolar.py
```

These operations can download large archives. Preserve the supplied manifests and verify fingerprints against the recorded study rather than changing partitions. See RUNBOOK.md for the seven published-figure reference cases and the separate microscopy analysis. Availability and original dataset terms remain controlled by their authors.

## Checks and experiments

Geometry/protocol checks: `python -m unittest test_geometry test_protocol -v`. Native existing-mask checks after data restoration: `python -m unittest test_soilingnet test_desolar -v`. With the server running, application suites are `python -m unittest test_assessment_api test_uav_api -v`; source/UAV examples must first be restored. JavaScript checks use `node --test` in the relevant prototype folder.

The complete source comparison is recorded in `runs/pilot_v2/comparison.json`; target choices in `runs/desolar_v1/selection.json`; matched test outputs in `runs/desolar_v1/results.json`; the separate controlled-camera study in `runs/soilingnet_v1/results.json`. Initial validation selects U-Net, target validation selects SegFormer with area loss. Do not choose a replacement from the observed test ranking.

The training and evaluation scripts, six-epoch protocols, frozen histories and per-image native counts are included. See `train_desolar.py --train-only` and `train_soilingnet.py --train-only` for fitting before final scoring. The source runbook explains the initial four-model schedule. Rerunning training can produce numerical differences and should use a separate output copy so that recorded evidence remains intact.

The 40-page report's editable LaTeX is under `segmentation-study/report-2026-12-17/source/`. Compile Dissertation.tex with XeLaTeX/BibTeX or Tectonic. Report illustrations are included; original training images are not needed for typesetting. The reviewed nine-page paper and earlier dated reports are retained separately.
