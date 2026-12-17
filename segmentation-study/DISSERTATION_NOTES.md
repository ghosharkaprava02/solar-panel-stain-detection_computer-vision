# Dissertation evidence notes

This is a writing/evidence map, not a completed dissertation. Quote results from `STUDY_REPORT.md` and the underlying JSON after training finishes. Never substitute another paper's metrics for our results.

## Research question and contribution

How do a conventional encoder-decoder baseline, a transformer segmenter and two modern convolutional systems compare for localising visible solar-panel soiling and estimating cropped-image coverage, under a source-family/capture-date split? How far does the resulting mask-area decision transfer to a separate clean/dirty image collection?

The defensible contribution is the audited public-data pipeline, grouped system comparison, percentage-error evaluation, deployment prototype and documented transfer limitations. Using a recent backbone alone is not a novel segmentation method. Publication readiness depends on stronger evidence and an appropriate research contribution; it is not guaranteed by a functioning app.

## Methods to report precisely

- Data: 42,840 Translucent pairs represent 84 source families. The pilot samples 1,029 training pairs from 49 families and uses 14 validation and 21 test source-photo candidates on disjoint capture dates. Physical-panel/site disjointness is not established.
- References: author JPEG masks, threshold >=128 to binary PNG. Label noise and native 127×131 resolution limit boundary precision. Generated training images and original source-photo candidates remain labelled separately.
- Training: all encoder/decoder parameters fine-tuned; ImageNet-based public encoder weights, with FCMAE provenance recorded for ConvNeXt V2. All systems use 128×128 inputs, the same normalization, paired random flips and brightness, AdamW (lr .0003, weight decay .0001), batch 8 and six epochs. Five samples are dropped from a shuffled 1,029-example training set per epoch to keep batch size eight: 128 updates/epoch, 768 updates/system. Different deterministic shuffle sequences and different model capacities/pretraining limit causal architecture comparisons.
- Architecture variants: SMP U-Net/ResNet34; SMP SegFormer/mit_b0 with decoder width 128; SMP UPerNet with ConvNeXt V2-Atto or MobileNetV4-Conv-Small and decoder width 128. Report implemented variants, not an exact reproduction of every original paper.
- Loss: equally weighted binary cross-entropy and per-image soft Dice loss. Best checkpoint uses validation mean Dice at threshold .5. The final pixel threshold is chosen from .1,.2,…,.9 by validation mean Dice; validation then selects the system. Test data never chooses an architecture, checkpoint or threshold.
- Pixel metrics: per-image foreground Dice = 2TP/(2TP+FP+FN); IoU = TP/(TP+FP+FN). Report their image means. Pixel precision/recall aggregate foreground counts across the test set. Both-empty Dice/IoU is defined as 1; no foreground prediction yields zero precision in the implementation. There are no independently verified clean source photos in this pixel pilot.
- Coverage = 100 × stain pixels / supplied crop pixels. MAE = mean absolute predicted-minus-reference coverage in percentage points. A correct percentage can still have the wrong spatial mask; Dice/IoU must accompany it.
- External classification: pinned PVSDL test cohort, 25 clean/25 dirty publisher labels before exact-duplicate exclusions. Fixed dirty rule >=0.5% predicted frame pixels; report confusion matrix, balanced accuracy, F1, specificity and ROC AUC. This set has no pixel references. Full-scene backgrounds create an explicit domain stress test; no external score changes selection.
- Inspection demonstration: reference and predicted coverage each compared with a prespecified 10% rule. Their agreement is not validated cleaning economics, power loss or expert maintenance accuracy.
- Runtime: use `latency.json` for warmed CPU forward timings. The original `batchInferenceMsPerImage` field includes scoring overhead and must not be described as pure inference speed. Record hardware, threads and input size.

## Suggested chapter evidence

1. Introduction: localise soiling, estimate assessable coverage, support inspection; distinguish visual detection from energy/economic conclusions.
2. Related work: U-Net, SegFormer, ConvNeXt V2, UPerNet, MobileNetV4, public soiling datasets and domain shift. Explain why prompt-generated masks cannot independently validate themselves.
3. Data and methodology: `DATA_REGISTER.md`, `EXPERIMENT_LOG.md`, frozen manifests, leakage audit, protocols and dependency versions.
4. Experiments: actual results table, `comparison.png`, `training-curves.png`, `qualitative.png`, external classification confusion matrices and fixed policy agreement. The qualitative examples are coverage-ranked, not picked for favourable predictions.
5. Discussion: small family/date sample, low resolution, shared source panel background, all-stained pixel references, system/pretraining differences, external label provenance, uncertain geometry and single-seed convergence. Include failed transfer rather than hiding it.
6. Conclusion and further evidence: validated independent real stain masks, clean negatives, repeated seeds, longer convergence checks, robust module extraction, coverage calibration and cleaning/energy measurements. A future 3D study additionally requires a reconstructed mesh with scale/visibility accounting and area-weighted stain projection; counting image pixels alone does not estimate general 3D surface area.

## Diagnostic-driven extension

Use ADAPTATION_REPORT.md for the real-clean-negative experiment. The first external 50-image set is diagnostic after its false-positive failure informed development. The extension froze new training/validation/test cohorts before training. Its fresh 100-image test measures image-class agreement; it is not a real pixel benchmark. Clean negative masks are weak training targets and must be described that way. Baseline retention is a legitimate negative result when the predefined adaptation criteria are not met. Do not present a rejected checkpoint as an improved deployed model.

Further positive-domain adaptation could use public dirty image labels through an explicitly weak classification/MIL loss, but that would still not independently validate real stain boundaries or percentages. It is not implemented or evaluated in this experiment. A final study needs a new held-out evaluation design before additional test-driven iterations.

## Core references

- Go et al. (2024), *Unified Generative Data Augmentation for Efficient Solar Panel Soiling Localization*: https://doi.org/10.3390/electronics13244859
- Ronneberger et al. (2015), *U-Net*: https://arxiv.org/abs/1505.04597
- Xie et al. (2021), *SegFormer*: https://arxiv.org/abs/2105.15203
- Woo et al. (2023), *ConvNeXt V2*: https://arxiv.org/abs/2301.00808
- Qin et al. (2024), *MobileNetV4*: https://arxiv.org/abs/2404.10518
- Xiao et al. (2018), *Unified Perceptual Parsing for Scene Understanding*: https://arxiv.org/abs/1807.10221

The model sources, pretrained-weight terms and dataset licences require separate attribution. Do not claim all downloaded artifacts have the same licence.

## Final report and accepted extension

The current editable dissertation-support technical report is submission/TECHNICAL_REPORT.md; its 14-page visually checked PDF is in the project root output/pdf. It covers the original comparison, rejected transfer experiments, accepted public-image screening, optional sensitivity tradeoff, full-image/four-corner geometry, deployment checks and limitations. FINAL_MODEL_CARD.md and README.md contain the current settings and metrics. Earlier notes above describe the initial pilot stage and must not be substituted for the updated transfer results. Formal university formatting, required word count and declarations remain unconfirmed. Independent real-photo stain-area truth is still unavailable.

## Coverage-validation extension — 11 December 2026

Frame the new contribution as reproducible measurement validation and failure-aware reporting without newly drawn labels. Present the evidence hierarchy explicitly: source-family pixel benchmark; limited published-real raster references; controlled support on real backgrounds; separate microscopy expert measurements; image-class tests; per-upload transformation sensitivity.

Include the failed controlled-training trial and validation safeguards. Report sample sizes and denominators: seven author-selected publication examples are not seven independent sites; 136 composites use eight test backgrounds. Do not count synthetic variants as independent real panels. Reference extraction/resampling uncertainty can dominate the small SegFormer/ConvNeXt difference. Avoid significance or final winner claims. Do not select an architecture after inspecting these seven cases.

The reporting refusal was added after the publication diagnostic and must be described as an operational correction, not independently validated selective accuracy. The 32 real-class diagnostic withholds 18 cases, reducing availability; remaining correctness is unknown. Orientation ranges are not calibrated intervals (only 3/21 source references inside). Otsu/microscopy expert differences are not RGB-model errors. The prior dissertation draft remains historical; integrate the new addendum and limits when preparing the final university submission.

## Existing-mask real-image extension - 14 December 2026

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.

Use the matched De-Solar before/after comparison for area claims. Do not compare its error directly to the older seven-figure-reference score or to SoilingNet full-photo error: source, reference and denominator differ. Report categories, components, frame metrics and group-balanced metrics separately. The source-camera and UAV fits have different seed/epoch budgets. Single-seed six-epoch target runs do not establish an architecture ranking or state-of-the-art result. The fixed loss ablation tests area fidelity conditional on architecture and split. Cluster bootstrap intervals are descriptive because grouping does not prove independence. Retain negative global guards. No manual student annotation or pseudo-mask-as-truth claim is needed.
