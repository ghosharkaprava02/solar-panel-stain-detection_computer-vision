# First real-data detection experiment

Both systems predict from images alone. The table compares class-agnostic bounding-box localisation, not percentage-area accuracy.

| Method | Test AP50 | Test AP50–95 | Precision | Recall | F1 | Validation-selected confidence |
|---|---:|---:|---:|---:|---:|---:|
| legacy_real_v1 | 0.13% | 0.05% | 2.33% | 2.30% | 2.31% | 0.85 |
| yolo11n_real_v1 | 34.47% | 15.04% | 33.02% | 40.23% | 36.27% | 0.10 |

The official two-class detector metrics are stored separately in `runs/yolo11n_real_v1/metrics.json`. They answer a different question because they distinguish dust from bird droppings.

## Uncertainty and interpretation

Paired group-bootstrap AP50 difference, 95% percentile interval: 23.43 to 52.58 percentage points. This interval is conditional on the automated groups and small dataset, not proof of new-site generalisation.

- Small same-source evaluation; physical-panel/site independence remains unverified.
- Some images were inspected qualitatively before the new experiment.
- No clean-panel-only negative evaluation set. No validated real-pixel stain percentage, power loss, or cleaning threshold.
- Legacy segmentation is converted to component boxes; the comparison evaluates localisation, not mask quality.
- Only supplied public author box labels are references; no machine-generated drafts used as truth.
