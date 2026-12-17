# Final deployed model card

Date: 9 December 2026. Research prototype; user-selected panel geometry is optional.

The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice 0.8393, coverage MAE 0.708 pp. Publisher image-label test N=255: balanced accuracy 83.26%, specificity 85.82%, dirty recall 80.70% (TP 92, TN 121, FP 20, FN 22). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy 86.11%.

The optional Sensitive setting increases pooled source pixel recall from 93.07% to 95.72%, while precision decreases from 95.04% to 90.91% and coverage MAE rises to 1.091 pp. Balanced remains the default. Independent real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.

## Prediction chain

1. EXIF-oriented RGB photograph; whole image by default, or validated four-corner homography to one planar rectangle.
2. U-Net/ResNet34, 128 x 128 input, ImageNet normalization, original validation-selected checkpoint. Resize probability to native assessed image; threshold .4 in Balanced.
3. MobileNetV4-ConvSmall frozen ImageNet encoder at 224; train-only StandardScaler + balanced LogisticRegression C=.1. If image dirty score is below .5, suppress the final mask. Score is not calibrated confidence. Raw mask remains accessible and disagreement is exposed.
4. Sensitive additionally blends .75 neural + .25 colour/texture probabilities and uses pixel threshold .25. Colour features operate at max side 512 without upscaling. It is an optional recall tradeoff selected by validation guards.
5. Percentage uses exact final-mask counts divided by assessed pixels. A .5% presence rule is separate from the illustrative adjustable 10% review flag.

## Training and data

Four systems trained six epochs, seed 42, at 128 resolution. AdamW (.0003 learning rate, .0001 weight decay), half BCE/half soft Dice. Public Translucent source-family/date split: 49 training families (1,029 pairs), 14 validation and 21 test source-photo candidates. Primarily generated source release; independent camera provenance and site separation are unverified. Screening uses 1,186 publisher training photos plus 49 author-source training photos; 254 publisher validation images select its settings. Existing public class labels and author masks only. No new human annotation.

## Appropriate interpretation

Source-pixel scores are not independent real-area scores. The full publisher test has prior diagnostic/test history and is reported together with the small previously unused subset. The default model misses 22 of 114 dirty test photographs. A zero is not proof of cleanliness. Reflections, shadows, diffuse dust, bird droppings, watermarks, tiny stains and unfamiliar scenes can cause errors. Blank-image abstention is not full out-of-distribution detection.

Homography supports planar area fractions only with correct rectangular boundaries and negligible lens distortion. Whole-image fractions include backgrounds. Metric surface area, curved surfaces, 3D reconstruction, uncertainty calibration, power-loss prediction, cleaning economics, production deployment and universal arbitrary-photo accuracy are not established. All relevant model file hashes and geometry are included in assessment JSON.

## Traceability

Frozen metrics and per-case outputs: runs/pilot_v2, runs/screening_v1 and runs/refinement_v1. Post-selection native-image verification: runs/deployment-verification.json. Training package versions: requirements.lock.txt. Checkpoints are included; package checksums and source attribution are supplied. See DATA_REGISTER.md and EXPERIMENT_LOG.md for provenance, rejected experiments and history.

## Coverage-validation extension — 11 December 2026

The 9 December model weights and screening head remain unchanged (six SHA-256 comparisons passed). A newly trained HGB pixel component failed the preregistered validation guards and is not activated. Existing source/class scores above describe the earlier forced-rule system, not newly measured field-area accuracy.

Seven published real-panel photo/reference pairs are now a limited approximate diagnostic: forced-rule Balanced Dice 0.7286 and area MAE 17.51 pp; raw U-Net MAE 13.71 pp, SegFormer-B0 6.44 pp, ConvNeXt V2 6.56 pp. These selected raster illustrations are not a representative final holdout; reference-extraction sensitivity reaches approximately 14.57 pp on one case. No model is selected using these outcomes. The retained model has 29.92 pp MAE on 136 rendered-support test composites. A separate eight-micrograph fixed Otsu comparison has 5.80 pp MAE versus expert median; it is a different modality, not neural model validation.

Reporting policy version 2 adds four-orientation sensitivity diagnostics and disputed-zero refusal. If screening suppresses a raw mask of at least 0.5%, `coverageReportable=false`, `reportableCoveragePct=null`, and the cleaning-threshold decision is null. Legacy `coveragePct` remains the forced-rule count for historical reproducibility. A stable result can be wrong and the transformation range is not a confidence interval. The refusal rule was added after inspecting the publication diagnostic; it has no independent selective-accuracy claim. See COVERAGE_VALIDATION_RUNBOOK.md and submission/COVERAGE_VALIDATION_ADDENDUM.md.

## Existing-mask real-image extension - 14 December 2026

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

Two architectures (U-Net/ResNet34, SegFormer-B0) and two objectives (standard0.5 BCE+0.5 Dice; same loss plus1.0 soft area-fraction L1). Input192, batch8, seed42, six epochs, AdamW0.0001/weight decay0.0001. Two frozen-encoder epochs with encoder batchnorm in eval mode, then four full fine-tuning epochs. Fixed validation grid0.2..0.7. Selection minimizes category-macro/group-balanced coverage error with Dice>=0.60 and a raw-U-Net non-degradation guard. All selection/promotion records precede test scoring. A validation winner is not replaced by a better descriptive test result.

Global default activation checks: targetCoverageGain15Percent=True, targetDiceGuard=True, sourceDiceGuard=False, sourceAreaGuard=True, publisherClassGuard=False. The original Balanced default and optional Sensitive profile remain preserved. The optional UAV research profile is available only after target eligibility and completed held-out evaluation; it has no inherited image-level screening head. A new-domain score does not silently erase failed old-domain guards.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.

Separate SoilingNet original-mask study:184 originals, all368 Git blob checksums verified;121/36/27 by held-out dates; two architectures/two seeds/twelve epochs. Validation-selected segformer_b0_seed42: full-photo test area MAE 0.874 pp and Dice 0.5925; earlier complete Balanced MAE 35.322 pp on the same27 photos. Only three test dates from the shared DeepSolarEye controlled-deposition setup; not independent multi-site field evidence. Its model failed global promotion safeguards and is not deployed as the new default.
