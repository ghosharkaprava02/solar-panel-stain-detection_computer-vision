# Segmentation study report

## Scope

Initial single-seed, low-resolution pilot. Selection uses validation Dice, not test ranking. No new human labels were created.

## Pixel metrics on the released source-photo subset

| Model | Validation Dice | Test Dice | Test IoU | Crop coverage MAE (pp) |
|---|---:|---:|---:|---:|
| U-Net / ResNet34 | 0.7347 | 0.8393 | 0.7433 | 0.71 |
| SegFormer-B0 | 0.6614 | 0.8299 | 0.7316 | 0.88 |
| UPerNet / ConvNeXt V2-Atto | 0.6975 | 0.8498 | 0.7553 | 0.66 |
| UPerNet / MobileNetV4 | 0.6442 | 0.7701 | 0.6754 | 1.25 |

Validation-selected model: **U-Net / ResNet34**.

## External image classification stress test

These are image-level publisher labels, not stain masks. Source: https://huggingface.co/datasets/asdmd/PVSDL_DATASET. Full-scene backgrounds may violate the cropped-panel training assumption. The policy is fixed at 0.5% predicted frame pixels. No external score selects a model or threshold.

| Model | Accuracy | Balanced accuracy | F1 | Clean specificity | ROC AUC |
|---|---:|---:|---:|---:|---:|
| U-Net / ResNet34 | 0.5000 | 0.5000 | 0.6667 | 0.0000 | 0.5648 |
| SegFormer-B0 | 0.5000 | 0.5000 | 0.6667 | 0.0000 | 0.5776 |
| UPerNet / ConvNeXt V2-Atto | 0.5000 | 0.5000 | 0.6667 | 0.0000 | 0.6712 |
| UPerNet / MobileNetV4 | 0.5000 | 0.5000 | 0.6667 | 0.0000 | 0.5968 |

Unique external images included: 50. Site/near-duplicate independence remains unverified.

| Model | Dirty TP | Clean TN | Clean FP | Dirty FN |
|---|---:|---:|---:|---:|
| U-Net / ResNet34 | 25 | 0 | 25 | 0 |
| SegFormer-B0 | 25 | 0 | 25 | 0 |
| UPerNet / ConvNeXt V2-Atto | 25 | 0 | 25 | 0 |
| UPerNet / MobileNetV4 | 25 | 0 | 25 | 0 |

## Descriptive coverage breakdown

Bins were fixed before test scoring and describe crop coverage, not power-loss severity. These are small groups, not independent clinical/maintenance categories.

| Model | Reference crop coverage | N | Mean Dice | Coverage MAE (pp) |
|---|---|---:|---:|---:|
| U-Net / ResNet34 | 0–1% | 3 | 0.5642 | 0.27 |
| U-Net / ResNet34 | 1–10% | 9 | 0.8307 | 0.64 |
| U-Net / ResNet34 | 10–100% | 9 | 0.9396 | 0.92 |
| SegFormer-B0 | 0–1% | 3 | 0.5507 | 0.18 |
| SegFormer-B0 | 1–10% | 9 | 0.8170 | 0.69 |
| SegFormer-B0 | 10–100% | 9 | 0.9360 | 1.31 |
| UPerNet / ConvNeXt V2-Atto | 0–1% | 3 | 0.6336 | 0.19 |
| UPerNet / ConvNeXt V2-Atto | 1–10% | 9 | 0.8271 | 0.54 |
| UPerNet / ConvNeXt V2-Atto | 10–100% | 9 | 0.9445 | 0.94 |
| UPerNet / MobileNetV4 | 0–1% | 3 | 0.2825 | 0.17 |
| UPerNet / MobileNetV4 | 1–10% | 9 | 0.7787 | 0.92 |
| UPerNet / MobileNetV4 | 10–100% | 9 | 0.9241 | 1.94 |

## Size and CPU forward timing

CPU-only warmed forward pass, batch 1, float32, 128x128; 4 intra-op/2 inter-op threads, 5 warmups and 30 timed calls. Excludes I/O, preprocessing, resizing, thresholding, model load and scoring. Hardware/environment-specific; not drone end-to-end performance.

| Model | Parameters (M) | Median forward (ms) | p95 (ms) |
|---|---:|---:|---:|
| U-Net / ResNet34 | 24.44 | 208.2 | 283.9 |
| SegFormer-B0 | 3.45 | 82.2 | 125.5 |
| UPerNet / ConvNeXt V2-Atto | 5.58 | 190.5 | 476.2 |
| UPerNet / MobileNetV4 | 4.51 | 399.0 | 940.0 |

## Experimental inspection policy

The 10% crop-coverage rule is prespecified for demonstration. Agreement is computed against the same rule applied to author masks; it does not establish an economically correct cleaning decision.

- U-Net / ResNet34: rule agreement 100.0%, TP=9, TN=12, FP=0, FN=0.
- SegFormer-B0: rule agreement 100.0%, TP=9, TN=12, FP=0, FN=0.
- UPerNet / ConvNeXt V2-Atto: rule agreement 100.0%, TP=9, TN=12, FP=0, FN=0.
- UPerNet / MobileNetV4: rule agreement 100.0%, TP=9, TN=12, FP=0, FN=0.

## Inference example

See `runs/example/prediction.json`, `mask.png` and `overlay.png`. A 10% visual-coverage policy flags an image for cleaning review. It is not a verified maintenance or energy-loss label.

## Interpretation and remaining work

- The Translucent release is primarily generated data. Source-camera candidate names and appearance are not independent acquisition verification.
- 42,840 pairs correspond to only 84 source families. The pilot uses 49 training families, 14 validation and 21 test families separated by capture dates.
- No exact decoded source-image or binary-mask overlap crosses splits, but 37 perceptual similarity candidates were flagged. Physical-panel/site independence is not established; see DATA_REGISTER.md.
- Masks originate with the public authors, with JPEG artefacts thresholded at 128. No hand masks or automatic proposal masks from the previous study are used.
- Coverage is a fraction of the supplied cropped image. Independently annotated glass boundaries and calibrated geometry are not available.
- This is a system comparison with different backbones/pretraining. It does not isolate decoder effects or establish a statistically final winner.
- Stronger claims need more seeds, higher-quality real pixel references, clean negatives, longer convergence checks and validation of automatic panel-region extraction.
- Neither soiling presence nor a coverage threshold alone proves that cleaning is economically required.

## Provenance

Translucent authors: https://translucentdata.github.io/Tanslucentdata.github.io/ ; paper: https://doi.org/10.3390/electronics13244859 . Model implementations: segmentation-models-pytorch 0.5.0, timm 1.0.22. ConvNeXt V2 official weights carry separate terms. Do not assume the article licence covers dataset redistribution.

## Figures and reproducibility

![Model comparison](runs/pilot_v2/comparison.png)

![Coverage-ordered test examples](runs/pilot_v2/qualitative.png)

![Training curves](runs/pilot_v2/training-curves.png)

See RUNBOOK.md for test commands, DATA_REGISTER.md for sources, EXPERIMENT_LOG.md for decisions/failures and DISSERTATION_NOTES.md for the evidence-to-chapter map. Raw scores, model checkpoints and evidence hashes are preserved under runs/pilot_v2/.
