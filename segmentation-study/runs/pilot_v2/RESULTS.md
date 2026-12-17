# Four-model pixel segmentation pilot

Selection uses validation only. Full results and limitations: ../../STUDY_REPORT.md

| Model | Test Dice | Test IoU | Crop coverage MAE (pp) |
|---|---:|---:|---:|
| unet_resnet34 | 0.8393 | 0.7433 | 0.71 |
| segformer_b0 | 0.8299 | 0.7316 | 0.88 |
| upernet_convnextv2_atto | 0.8498 | 0.7553 | 0.66 |
| upernet_mobilenetv4 | 0.7701 | 0.6754 | 1.25 |
