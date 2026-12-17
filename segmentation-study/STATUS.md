# Current project status

Updated 9 December 2026. All planned local training stages have finished; this file is no longer an epoch monitor.

The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice 0.8393, coverage MAE 0.708 pp. Publisher image-label test N=255: balanced accuracy 83.26%, specificity 85.82%, dirty recall 80.70% (TP 92, TN 121, FP 20, FN 22). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy 86.11%.

The optional Sensitive setting increases pooled source pixel recall from 93.07% to 95.72%, while precision decreases from 95.04% to 90.91% and coverage MAE rises to 1.091 pp. Balanced remains the default. Independent real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.

Completed: four-model pilot; clean-negative, weak-positive and standalone pixel-model trials (rejected); accepted screening; optional sensitivity refinement; full-image/four-corner application; protocol, geometry, JavaScript and live API checks. Final submission assembly and its evidence are under output/submission in the project root. See README.md, FINAL_MODEL_CARD.md and PROJECT_TRACKER.md for the authoritative current scope.

## Coverage-validation extension — 11 December 2026

Completed: seven approximate existing real-panel reference pairs and six frozen-system diagnostic; 816 rendered composites with separated backgrounds; guarded training experiment rejected; eight real-glass expert-area comparisons; automatic four-orientation diagnostics and disputed-zero refusal; updated evidence page, saved-reference restoration and API/unit/regression checks. A dated addendum and separate portable review package accompany the original preserved 9 December submission.

Not established: representative natural-stain area accuracy, a superior real-field architecture, calibrated uncertainty, optimal cleaning economics, physical square metres or general 3D performance. The limited published diagnostic shows a substantial error gap (Balanced forced-rule MAE 17.51 pp); the rendered stress test is also difficult (29.92 pp). These results must appear alongside the earlier source-domain scores. No university-specific dissertation formatting or acceptance is claimed.

## Existing-mask real-image extension - 14 December 2026

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

Global default activation checks: targetCoverageGain15Percent=True, targetDiceGuard=True, sourceDiceGuard=False, sourceAreaGuard=True, publisherClassGuard=False. The original Balanced default and optional Sensitive profile remain preserved. The optional UAV research profile is available only after target eligibility and completed held-out evaluation; it has no inherited image-level screening head. A new-domain score does not silently erase failed old-domain guards.

Separate SoilingNet original-mask study:184 originals, all368 Git blob checksums verified;121/36/27 by held-out dates; two architectures/two seeds/twelve epochs. Validation-selected segformer_b0_seed42: full-photo test area MAE 0.874 pp and Dice 0.5925; earlier complete Balanced MAE 35.322 pp on the same27 photos. Only three test dates from the shared DeepSolarEye controlled-deposition setup; not independent multi-site field evidence. Its model failed global promotion safeguards and is not deployed as the new default.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.

The separate real-image addendum, actual verification logs and a dated local review package accompany the preserved earlier artifacts. University-specific dissertation formatting and publication acceptance are not established.
