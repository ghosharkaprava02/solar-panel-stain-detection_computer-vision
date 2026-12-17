# Project audit — Solar Panel Stain Detection

Reviewed: 4 November 2026  
Repository: https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision  
Commit reviewed: b1aa78fed4378b85b1325c799a9152c40e350eac  
Original local folder: C:\Users\ghosh\.gemini\antigravity\scratch\solar_panel_stain_detection

## Overall assessment

A substantial prototype has been implemented: synthetic data generation, a classical panel rectifier, segmentation and classifier training, inference, visual overlays, a Streamlit interface, ONNX export, and evaluation reports. The evidence does not establish a validated real-world inspection system. Several documentation claims go beyond the implementation, and evaluation defects must be corrected before reporting final performance.

This was a review, not a repair. No project code, data, weights, or GitHub content was changed.

## What is present and what was verified

| Component | Evidence and status |
| --- | --- |
| Data | 400 images and 400 masks tracked; all manifest paths exist in the repository tree. |
| Manifest | 280 training, 56 validation, 64 test images; 50 group IDs, with no group ID spanning splits. Actual proportions are 70/14/16%. |
| Labels | 120 clean, 146 dust, 90 bird-dropping, 44 mud images. All 400 severity labels agree with the manifest's recorded 10% coverage / 2% bird-blob rule. |
| Sources | 139 entries labelled Kaggle, 134 Mendeley, 127 Roboflow. These names are assigned by the synthetic generator, not proof of downloaded datasets. |
| Stage A | Edge detection, contours, quadrilateral selection, and homography are implemented. There is no learned YOLO detector or detector training loop. |
| Stage B | U-Net/ResNet34 training, Dice + Focal loss, frozen/unfrozen phases, cosine scheduling, early stopping, and flip TTA are implemented. Configured segmentation schedule is 2 frozen + 3 unfrozen epochs. |
| Baseline | ResNet18 classifier training, weighted classification loss, best-checkpoint saving, and optional inference ensemble are implemented. |
| Model artifacts | Two PyTorch checkpoints and two ONNX files are tracked, approximately 45 MB for each classifier artifact and 98 MB for each segmentation artifact. Presence alone does not verify their quality or parity. |
| Inference | Rectification, segmentation, coverage, connected components, grid percentages, severity rules, CSV output, and overlays are implemented. |
| Saved predictions | 139 rows and 139 overlays, all from the Kaggle-labelled synthetic folder; these include 96 training, 20 validation, and 23 test images. This is a demonstration batch, not a test-only evaluation. |
| UI | Streamlit upload, sample selection, threshold controls, TTA/ensemble switches, masks, grid table, and downloadable overlay are implemented. |
| Evaluation | Markdown report, four figures, robustness/source tables, and eight false-positive diagnostic images are present. |
| Tracking | Weekly progress tracker exists in CSV/TSV/HTML/XLSX formats, with a generation script. |
| Syntax | All nine local Python scripts parse successfully under Python 3.15. Their Git blob hashes match the reviewed GitHub versions. evaluate.py produces invalid-escape SyntaxWarnings. |
| Tests and automation | No automated test suite or CI workflow appears in the reviewed repository tree. |

There are no byte-identical duplicate raw images in the Git tree. This does not rule out perceptual duplicates.

## Findings requiring correction

### 1. Dataset provenance and real-world validation are not established — high priority

data_prep.py:278–309 randomly chooses a source name, generates an image with generate_photorealistic_solar_panel(), and saves it under the selected source directory. The 400 manifest IDs, paths, and masks follow this generation scheme. A viewed sample is visibly computer-generated.

The supplied pipeline does not download or ingest the named public datasets, and it does not perform SAM 2/CVAT annotation. DATASETS.md describes verified public sources and manual annotation, but several links point to platform homepages or generic identifiers. Their identities, licenses, and use are not substantiated by the implementation.

The current evidence supports a synthetic benchmark. It does not support the claim that these results demonstrate performance on three independent real datasets. Synthetic data can remain useful, but it needs honest provenance and a separate real-image evaluation.

### 2. Perceptual deduplication is calculated and then ignored — high priority

data_prep.py:335–339 computes perceptual-hash clusters, then executes a pass in the loop intended to update group IDs. Near-duplicate groups therefore do not influence splitting.

The existing site_array group IDs are assigned using sample index modulo a group count, rather than observed installation/session metadata. Groups do stay within splits, but this alone does not establish independence or deduplication. Splitting is a shuffled group partition, not label-stratified, and the split ratios are hardcoded. The documented corrupt/minimum-resolution quarantine process is not implemented.

### 3. Bird-dropping classification is applied to every stain component — high priority

infer.py:97–113 finds connected components in a binary stain mask. No stain-type classification is available. infer.py:166–180 nevertheless applies the 2% bird threshold to every large component and describes it as a bird blob.

For example, a contiguous 3% mud stain can trigger High Stain even though the stated policy only applies the 2% override to bird droppings. The 10% total coverage rule and training labels use different semantics. The UI repeats the unsupported bird-specific description.

A further label mismatch exists in synthetic generation: the maximum bird area is tracked per generated splatter, which can contain disconnected droplets, rather than by connected components in the final union mask.

### 4. Segmentation evaluation compares different coordinate systems — high priority

infer.py rectifies each input before prediction. evaluate.py:123–132 compares that prediction against the original ground-truth mask, resizing only when dimensions differ. It never applies the predicted homography to the ground truth.

Both original and rectified masks can be 512 × 512 while representing different geometry. This compromises interpretation of IoU, Dice, and boundary metrics, and also creates a training/inference mismatch because training uses unrectified input images. The pipeline needs a consistent panel-space ground truth and a clearly defined coverage denominator.

### 5. Calibration uses evaluation labels — high priority

evaluate.py:197–203 fits temperature scaling on the same labels subsequently used to report calibrated ECE. On the default test run this leaks test labels into fitting.

Temperature must be fit on validation data, saved, and then applied unchanged to test data. The probability being calibrated is also a handcrafted coverage/blob proxy, rather than the baseline classifier probability; the report should describe that distinction. Calibration currently is not saved for use by the app.

### 6. Cross-dataset generalization claims are unsupported — high priority

evaluate.py:284–309 defines training subsets but never trains or loads source-excluded checkpoints. It groups predictions from the existing model by source. This is a per-source performance breakdown, not a train A+B / test C experiment.

All three source labels are assigned to samples from the same generator, further preventing a real domain-generalization conclusion. The maximum F1 drop of 0.04 is literal report text at evaluate.py:359, not a computed result.

Even as a simple source comparison, the lowest reported source F1 is 0.7483 versus overall 0.8745, a difference of 0.1262. The source maximum-to-minimum spread is 0.2517. Neither establishes the claimed 0.04 drop.

### 7. Saved metrics miss several acceptance targets

These are saved report values, not freshly reproduced model results:

| Metric | Saved result | Target | Assessment |
| --- | ---: | ---: | --- |
| IoU | 0.8032 | >= 0.700 | Meets stated target; geometry issue limits validity |
| Dice | 0.8784 | >= 0.800 | Meets stated target; geometry issue limits validity |
| Boundary F1 | 0.4127 | >= 0.750 | Below target |
| Macro-F1 | 0.8745 | >= 0.920 | Below target |
| High-class recall | 1.0000 | >= 0.950 | Meets target on 30 positive test examples |
| High-class precision | 0.7895 | No stated threshold | Eight false positives |
| ROC-AUC | 0.9529 | >= 0.950 | Meets stated target for handcrafted score |
| Coverage MAE | 5.45 percentage points | <= 2.50 | Above error target |
| Calibrated ECE | 0.1790 | <= 0.050 | Above error target; also fitted on test labels |

Saved confusion matrix: TN 26, FP 8, FN 0, TP 30. Its derived macro-F1 agrees with the report. Zero false negatives on these 30 synthetic positive cases does not establish general real-world recall.

Independently recomputing the Kaggle-labelled test subset from saved predictions gives 23 cases, TN 8, FP 2, FN 0, TP 13, macro-F1 0.90873, and coverage MAE 6.93783 percentage points, matching its saved source slice.

The dust slice has 15.17 percentage-point coverage MAE. Mud macro-F1 is 0.3077. The README highlights passing metrics but omits these misses. The report labels failing coverage error as “High Precision” and failing ECE as “Calibrated.”

### 8. Stage A accuracy is not actually measured

train_panel_detector.py:97–107 falls back to cropping the frame margins when no quadrilateral is found. Its evaluation at lines 142–143 counts an output with shape 512 × 512 × 3 as a localization success.

A valid output shape does not demonstrate correct panel localization. Even non-panel inputs can produce a rectified output. There is no confidence/rejection path or annotated-corner accuracy evaluation. “100% background removal” is not supported.

### 9. Runtime and packaging need repair

- The original .venv references C:\Users\ghosh\anaconda3\python.exe, which is missing. Invoking the environment fails before dependency imports.
- The system python command resolves to an unusable Windows App alias. A separate Python 3.15 interpreter was available for syntax validation, not a verified ML runtime.
- requirements.txt has lower bounds only, so it does not reproduce the environment used to train the saved models.
- evaluate.py uses pandas.to_markdown(), which requires tabulate; tabulate is not listed. make_excel.py imports openpyxl, also not listed.
- Several configuration options are advertised but ignored or hardcoded, including model selection/multiclass support, some training settings, and data split ratios.
- Missing segmenter checkpoints cause inference to initialize an untrained segmentation model and continue. Export similarly permits untrained weights. These should fail clearly.
- The Streamlit cache shares a mutable pipeline across sessions; sliders directly change shared thresholds, which can cause cross-session interference.
- ONNX export and random-input parity assertions are implemented, but the app and CLI still use PyTorch. No ONNX inference backend is integrated.
- make_excel.py writes to an absolute Antigravity path.
- README clone instructions still contain a placeholder repository URL.
- A MIT badge/statement exists, but no LICENSE file appears in the tree.

### 10. Documentation includes fixed or unverified conclusions

The report date is hardcoded to 6 October 2026. Cross-dataset drop, error-driver narratives, and “zero critical misses” commentary are partly hardcoded. These statements are not reliably derived from each evaluation run. The weekly tracker also remains dated 21 October and describes ongoing training despite later artifacts being present.

The 4 × 4 visualization measures visible stain coverage. No thermal measurements, electrical model, or validated hotspot-risk model is implemented; electrical hotspot and bypass-diode risk claims are therefore beyond what the code demonstrates.

## Validation limits

Reviewed the complete repository tree, all nine Python scripts, configuration, dataset documentation, manifest, saved predictions, evaluation report, source/slice tables, dependency list, and progress-tracker source. Viewed one original image. Checked local script hashes against GitHub, Python syntax, manifest integrity and rule consistency, group separation, exact-image duplication, saved prediction coverage, and classification/coverage arithmetic.

Did not rerun training, model inference, the Streamlit app, or ONNX parity. The original environment is broken, and existing binary weights were not deserialized. No runtime behavior or independently reproduced full test score is claimed.

## Recommended continuation order

1. Preserve the existing prototype and artifacts, then establish a supported, reproducible Python/ML environment in this workspace.
2. Correct documentation to distinguish synthetic data from verified real sources; collect real images and independently reviewed masks with provenance.
3. Fix deduplication, splitting, geometry alignment, and bird-specific severity semantics before retraining.
4. Fix calibration and source-held-out evaluation; persist per-image test predictions and compute report claims from actual results.
5. Validate on real held-out data, address dust coverage and false positives, and compare segmentation versus classifier baselines.
6. Harden the UI/model-loading behavior, integrate ONNX if needed, and update the README and progress tracker with verified outcomes.

