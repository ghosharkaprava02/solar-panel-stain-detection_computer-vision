# Coverage-validation extension: reproduction and interpretation

11 December 2026. Existing author references only; no new hand-drawn masks. Run from `segmentation-study` using the pinned project environment. The 9 December submission ZIP is preserved separately. Full original-photo cohorts are omitted from the compact package; restore them before running full-cohort experiments.

## Recorded stage order

1. Read `coverage-validation-protocol.json`, including its amendments and post-diagnostic reporting-policy history. Existing result guards deliberately preserve completed runs. Use a separate research copy to repeat training.
2. `python restore_frozen_data.py` restores original source/PVSDL photographs against the frozen manifests. Network access and disk space are needed. It does not create new splits.
3. `python acquire_coverage_references.py` retrieves RR2 public metadata and the official public dataset ZIP. The 48 selected files are verified against published SHA-256; source CSVs remain unchanged and ImageJ macros are not executed. `python microscopy_coverage.py` computes fixed Otsu/Triangle/IsoData comparisons with the ten actual expert rows per case. The primary method was declared before scores were computed.
4. `python prepare_controlled_coverage.py` creates, or restores from frozen records, 544 training, 136 validation and 136 test composites. Background partitions follow the original publisher partitions and are deduplicated. The artificial support is exactly counted; the background-clean labels are weak. No claim of natural-soiling truth follows from these masks.
5. `python train_coverage_extension.py` fits the saved 23-feature histogram gradient-boosted pixel component on training pixels only. Twenty-five blend/threshold settings are compared on validation, subject to source and image-class safeguards. No candidate passed; the old default was retained before controlled-test scoring. Do not activate the rejected classifier manually.
6. `python acquire_published_figure.py` obtains and verifies the openly licensed Figure 16. `python published_figure_validation.py` extracts seven photo/reference pairs, audits prior-data overlap and scores six already frozen systems. It does not train or select a model. The extraction coordinates, grayscale/border sensitivity, hashes, per-case metrics and selected-publication limitations are retained.
7. `python audit_coverage_stability.py` checks four orientations on 21 source cases and fixed-seed 16 clean/16 dirty publisher cases. Results are diagnostic; the range is not a confidence interval. `runs/coverage_stability_v1/reportability.json` records the later disputed-zero refusal policy and availability cost.
8. `python coverage_validation_figures.py` needs Matplotlib in the training/research environment. `python build_coverage_validation_report.py` needs ReportLab and pypdf in a document environment. The latter writes the separate addendum, preserving the earlier report.

The current workspace executable is `../solar-real-data/.venv-train/Scripts/python.exe`. The CLI option `predict.py --check-stability` enables orientation diagnostics; the website enables them automatically. Omitting the CLI option avoids those extra passes, without changing the identity prediction.

## Checks

```powershell
python -m unittest test_coverage_validation test_protocol test_geometry -v
node --test test-request.mjs test-canvas-geometry.mjs
# Start serve.py in another terminal first:
python -m unittest test_assessment_api -v
python smoke_app.py
python test_idle_connection.py
```

`SOLARSIGHT_TEST_URL` chooses an alternate API server, including the extracted review copy on port 4181. Unit tests cover exact renderer support, threshold arithmetic, equivariance and moving-mask failure, original reference units/checksums, background partitioning and published-mask geometry. API tests cover the new demos, optional diagnostics, saved-reference persistence and withheld percentages. A local same-environment portable-copy check is not a fresh-machine dependency-install test.

## Evidence to report

| Evidence | Result | Limit |
|---|---|---|
| Existing source-mask test, 21 families | Balanced Dice 0.8393; area MAE 0.708 pp | Source provenance/site independence unverified; not broad real-field area accuracy |
| Seven published real-panel raster references | Balanced forced-rule MAE 17.51 pp; raw U-Net 13.71 pp; SegFormer 6.44 pp; ConvNeXt V2 6.56 pp | Author-selected illustration, uncertain raster boundaries, correlated panels; no winner selected |
| 136 rendered-support test composites on eight held-out photo backgrounds | Retained Balanced MAE 29.92 pp | Rendered support and weak background-clean labels; transfer stress test |
| Eight real-glass microscopy expert-reference comparisons | Fixed primary Otsu MAE 5.80 pp vs expert median | Different modality/method; not RGB model validation and not exact pixel truth |
| Four-orientation diagnostics | Source: 2/21 flagged; real-class subset: 25/32 flagged | Stable can be wrong; only 3/21 source references inside range; not a calibrated interval |

The current UI withholds disputed zero percentages. On the seven publication cases this affects one case, and on the 32 real-class cases it affects 18. This rule was added after the publication diagnostic; do not describe it as independently validated selective accuracy. Official API measurement: `reportableCoveragePct` with `coverageReportable`. The legacy `coveragePct` alone is not a reporting decision.

## Next defensible research

Seek an original-camera real-panel dataset with existing independently produced stain masks and a separate validation/test protocol. The complete 100-image real test in Go et al. was not found as a verified public raw release. DeepSolarEye power-loss labels do not provide area truth; thermal panel masks do not identify RGB dirt; downloaded pseudo-masks cannot validate themselves. The Kaggle dust-segmentation candidate could not be verified through its anonymous API and was not adopted as independent truth.

If such public raw masks remain unavailable, distinguish the limited publication diagnostic and controlled experiment explicitly in the dissertation. A future measured-area target experiment can avoid hand annotation but requires physical capture and validates the chosen targets. Neither consistency nor weak labels can prove accurate natural-soiling area on arbitrary uploads.
