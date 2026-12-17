# SolarSight: solar-panel soiling coverage assessment

Working local application, four-model benchmark, public-data transfer experiments and dissertation-support evidence. Updated 14 December 2026. No new manual training annotation and no Anaconda are required.


<!-- REAL_DATA_LATEST_START -->
## Real-image masks: 14 December 2026

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

Use **Try real UAV panel** to load the median-reference Dirt test crop and select the **Real UAV panel coverage (research)** profile automatically. Then click Analyse photograph. The existing author mask supplies a reference percentage only for this demonstration. For uploads choose a close panel image or optionally select four outer corners; no brush labels are needed. Detection options retains the older Balanced and Sensitive profiles. The result and JSON disclose target scope; a zero is a model estimate, not proof of a clean panel. Orientation ranges remain sensitivity diagnostics, not confidence intervals. The adjustable review threshold remains illustrative.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.

Current report: ../output/pdf/SolarSight_Real_Image_Validation_Addendum.pdf ; editable source: submission/REAL_IMAGE_VALIDATION_ADDENDUM.md. Dated review package: ../output/submission/SolarSight_Real_Images_2026-12-14.zip. Earlier packages/reports remain separate.
<!-- REAL_DATA_LATEST_END -->

## Latest coverage-validation extension

Seven existing real-panel photograph/reference pairs were extracted automatically from a published figure and scored with six frozen systems. The deployed Balanced forced-rule coverage MAE is **17.51 percentage points**; raw SegFormer-B0 is descriptively lower at **6.44 pp**, but these seven selected, rasterised examples are too limited and uncertain to select a field winner. They are a developmental diagnostic, not a representative field benchmark. The original deployment remains validation-selected.

A new pixel component was trained using existing masks and automatically rendered stains. It failed the validation safeguards and was **not deployed**. Retained-model MAE on 136 background-separated rendered test composites is **29.92 pp**. This exposes a transfer gap; synthetic support is not independent natural-stain truth. A separate eight-image real-glass microscopy comparison uses published expert area tables and must not be confused with RGB-model validation.

The app now checks four orientations automatically and shows their percentage range as a sensitivity diagnostic, not a confidence interval. When image screening suppresses a substantial raw mask, the displayed percentage is **withheld** and no cleaning-threshold decision is made. Six original neural/screening artifacts remain unchanged.

Read [the current addendum](submission/COVERAGE_VALIDATION_ADDENDUM.md), the PDF at `../output/pdf/SolarSight_Coverage_Validation_Addendum.pdf`, and [the coverage-validation runbook](COVERAGE_VALIDATION_RUNBOOK.md). The earlier report and 9 December archive are preserved. The new dated package is `../output/submission/SolarSight_Coverage_Validation_2026-12-11.zip`.

## Run now

From this folder: `./start-solarsight.ps1`. Open http://127.0.0.1:4180 . This workspace reuses `../solar-real-data/.venv-train`. On another Windows computer, install Python 3.12 and run `./setup-solarsight.ps1` once, then the start script. [User guide](USER_GUIDE.md) includes the complete demonstration and interpretation.

The app defaults to the **entire uploaded image**. Optionally select **four corners of one flat rectangular panel**; it uses homography correction and reports the selected surface fraction. Points can be dragged or entered numerically. Results include overlay, binary mask, pre-screening mask, original-photo projection, saved assessment and JSON download. Selecting corners is optional interaction, not dataset annotation.

## Measured results

The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice 0.8393, coverage MAE 0.708 pp. Publisher image-label test N=255: balanced accuracy 83.26%, specificity 85.82%, dirty recall 80.70% (TP 92, TN 121, FP 20, FN 22). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy 86.11%.

The optional Sensitive setting increases pooled source pixel recall from 93.07% to 95.72%, while precision decreases from 95.04% to 90.91% and coverage MAE rises to 1.091 pp. Balanced remains the default. These historical source/class results differ from the new seven-example real-reference diagnostic above. Broad real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.

## Submission files

- [Technical report, editable source](submission/TECHNICAL_REPORT.md); PDF is under the project root `output/pdf/`.
- [Research runbook](RUNBOOK.md), [user guide](USER_GUIDE.md), [final model card](FINAL_MODEL_CARD.md).
- [Original four-model report](STUDY_REPORT.md), [data register](DATA_REGISTER.md), [experiment log](EXPERIMENT_LOG.md), [current status](STATUS.md).
- Project-wide history: `../PROJECT_TRACKER.md`. Earlier U-Net/YOLO work is preserved separately in the original workspace.
- Portable ZIP and checksummed extracted copy: project root `output/submission/`.

## Scientific scope

Translucent supplies source masks but is primarily generated from 84 families; the source-photo candidates are not an independent real-site test. Public PVSDL images supply clean/dirty classes only. Four systems were trained for six epochs at 128 pixels with one seed; validation selects U-Net. ConvNeXt V2 has a higher descriptive test Dice but does not replace it by test selection. Rejected clean-negative, weak-positive and standalone colour/texture experiments remain documented.

Coverage is predicted visible area, not dust mass, opacity, electrical loss or a calibrated cleaning-cost rule. The 10% flag is illustrative. Four-corner geometry assumes the correct flat rectangle and negligible lens distortion. Universal accuracy on any solar photo, general 3D surfaces and publication readiness are not established.
