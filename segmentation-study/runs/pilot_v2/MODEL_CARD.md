# Selected segmentation system model card

System: **unet_resnet34**. Selected using validation Dice only.

## Intended use

Research on visible stain localisation in already cropped solar-panel photographs. Outputs a binary mask, stain overlay and percentage of the supplied crop. A fixed visual threshold can flag a crop for inspection.

## Training and selection

Six-epoch CPU pilot, seed 42, 128×128 inputs. 24,436,369 trainable parameters. Pixel threshold 0.4, selected using validation only. See protocol.json for the loss, optimizer and pretrained encoder. Candidate models use different capacities and pretraining.

Public Translucent author masks: 49 training source families, 14 validation and 21 test source-photo candidates, split by capture day. 1,029 train pairs include highly correlated generated variants. Source photos are inferred from filenames/appearance, not verified independent camera acquisitions.

## Measured evidence

Source-domain held-out mean Dice: 0.8393; mean IoU: 0.7433; crop coverage MAE: 0.71 percentage points (21 images).

External publisher image-label cohort: balanced accuracy 0.5000; F1 0.6667; clean specificity 0.0000. Confusion counts TP=25, TN=0, FP=25, FN=0. Full-frame dirty rule is fixed at 0.5% predicted stained pixels. These are classification scores, not independent mask/area accuracy.

## Limits

- The pixel pilot contains no verified clean source negatives and is small, low resolution and single seed.
- Same physical panels/backgrounds may span held-out dates. Site independence is not established.
- External classification labels have no pixel masks; provenance/site independence and subtle-dust label reliability remain unverified.
- The automatic rectangular crop finder is a heuristic and may abstain or select incorrect geometry.
- Crop-pixel percentage is not calibrated whole-glass physical surface area, dust mass, power loss or a cleaning-cost optimum.
- Shadows, glare, diffuse dust, roofs and unseen panel types can generate errors.
- This system is not validated for autonomous cleaning or operational maintenance decisions.

## Test and reproduce

Use `start-test-screen.ps1` and http://127.0.0.1:4180, or `predict.py --image IMAGE --panel-crop --out runs/new-example` from the isolated project environment. `run-study.ps1` reproduces the pipeline with existing completed checkpoints. Use a new run name if changing budgets/settings.

## Attribution and terms

Data: https://translucentdata.github.io/Tanslucentdata.github.io/ and https://huggingface.co/datasets/asdmd/PVSDL_DATASET . Implementations: segmentation-models-pytorch and timm. Dataset, implementation and pretrained-weight terms are separate; check source terms before redistributing weights/data.

## Evidence files

`evidence.json` records archive/split/checkpoint hashes and a final-source snapshot. `comparison.json` contains every test image result. `EXPERIMENT_LOG.md` records setup failures and protocol limitations.

## Active clean-negative extension

The active local inference profile uses the validation-selected checkpoint from adaptation epoch 0 (0 retains the baseline). Weak clean-negative labels came from 128 public training images; 50 separate image-validation examples selected the checkpoint subject to a source-mask Dice guard. The original 50-image stress test is diagnostic, not the final test.

Fresh image-label holdout, N=100: balanced accuracy 0.5000, clean specificity 0.0000, dirty recall 1.0000, F1 0.6667. Paired source-mask test: Dice 0.8393, IoU 0.7433, crop coverage MAE 0.708 pp.

Fresh image labels still do not establish independent real stain-mask/area accuracy. See ADAPTATION_REPORT.md and runs/adaptation_v1/ for provenance, protocol, histories and the active checkpoint.
