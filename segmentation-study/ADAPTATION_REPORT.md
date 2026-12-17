# Real-clean-negative adaptation study

## Why this stage was added

The original four-model pixel pilot looked promising within its source domain, but its 50-image external diagnostic flagged every clean photo dirty. Those diagnostic images are not reused as a successful final test. This stage investigates whether public clean-image negatives reduce that failure without destroying stain localisation.

## Frozen design

- Architecture: U-Net/ResNet34, selected by the original pixel-validation rule before this extension. Other architectures were not retuned in this stage.
- Training negatives: 128 publisher-labelled clean photos from the public PVSDL training split. Their all-zero masks are weak training labels conditional on the image label being correct, not independently drawn pixel references.
- Original 1,029 positive training pairs and author masks remain unchanged.
- New validation: 25 clean + 25 dirty photos from the publisher validation split.
- Fresh final test: 50 clean + 50 dirty publisher test photos, excluding the original diagnostic cohort and audited for exact/very-close perceptual matches across cohorts.
- Three adaptation epochs, 128 steps per epoch, each batch four positive author-mask images plus four clean negatives. Learning rate .00003; BatchNorm running statistics frozen.
- Original pixel threshold retained; dirty image rule remains >=0.5% predicted frame pixels. No threshold search on the new test.
- Among baseline and three adapted checkpoints, maximize new validation balanced accuracy subject to source validation Dice falling no more than .05 from baseline. Ties prefer source validation Dice and then the earlier checkpoint.

Selected checkpoint: epoch **0** (0 means baseline retained). Source validation Dice 0.7347; new image-validation balanced accuracy 0.5000.

## Fresh image-label test

| System | Balanced accuracy | Precision | Dirty recall | Clean specificity | F1 | ROC AUC |
|---|---:|---:|---:|---:|---:|---:|
| Original selected U-Net | 0.5000 | 0.5000 | 1.0000 | 0.0000 | 0.6667 | 0.5764 |
| Baseline retained (no adapted checkpoint selected) | 0.5000 | 0.5000 | 1.0000 | 0.0000 | 0.6667 | 0.5764 |

| System | Dirty TP | Clean TN | Clean FP | Dirty FN |
|---|---:|---:|---:|---:|
| Original selected U-Net | 50 | 0 | 50 | 0 |
| Baseline retained (no adapted checkpoint selected) | 50 | 0 | 50 | 0 |

## Paired source-pixel re-evaluation

The same original 21-image source test is re-evaluated to describe the effect on localisation; it is not a new independent real-pixel benchmark.

| System | Dice | IoU | Crop coverage MAE (pp) |
|---|---:|---:|---:|
| Original selected U-Net | 0.8393 | 0.7433 | 0.708 |
| Baseline retained (no adapted checkpoint selected) | 0.8393 | 0.7433 | 0.708 |

## What these results mean

The fresh test measures agreement with publisher clean/dirty image labels under a fixed mask-area rule. It cannot prove that the predicted area is correct on those real images. The source-pixel metrics use a small, low-resolution, source-domain set with shared panel backgrounds. Physical-panel/site independence and image-label quality remain unverified.

This is an exploratory selected-system adaptation, not a final repeated-seed four-model superiority claim. Cleaning-review flags remain illustrative visual rules. Independent real stain masks, stronger geometry and energy/cleaning evidence are still needed for operational claims.

## Evidence and use

![Fresh-test confusion matrices](runs/adaptation_v1/confusion.png)

Source: https://huggingface.co/datasets/asdmd/PVSDL_DATASET . Revision, individual file hashes, split assignments and exclusions are in data/adaptation_v1/manifest.json. The initial diagnostic failure is preserved in STUDY_REPORT.md.

The local screen uses the validation-selected adaptation profile after this stage completes. Open http://127.0.0.1:4180 and choose “Try a held-out example”, or upload a photo. No brush labels are required. Masks/percentages on an uploaded photo are predictions, not known ground truth.
