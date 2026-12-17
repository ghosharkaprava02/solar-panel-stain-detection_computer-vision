# Pixel segmentation pilot results

Single seed, 128px input, authors source-photo candidates held out by capture day. These are pilot metrics, not independent external-site validation.

| Model | Test Dice | Test IoU | Crop coverage MAE (pp) | Threshold |
|---|---:|---:|---:|---:|
| upernet_mobilenetv4 | 0.7701 | 0.6754 | 1.25 | 0.10 |

Validation-selected model: upernet_mobilenetv4.

Pilot. Source-camera subset is identified by filename and inspected appearance, not verified against original camera files. It is not the authors independent 100-image external test set.
Mask fraction of the supplied cropped image. No independently annotated glass mask, metric geometry, or validated economic cleaning threshold.
No confirmed clean negative source photos. Clean specificity/classification accuracy is not estimable from this pilot.