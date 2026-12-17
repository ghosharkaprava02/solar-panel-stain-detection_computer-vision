# Automatic real-data experiment

This experiment uses only publicly available data and existing author annotations. It requires no new drawing, brushing, hand labelling, account signup or paid annotation service.

## Step 1. Acquire and verify the public dataset

`node acquire-data.mjs` downloads the authors' UAV-soiling archive if missing, or verifies the existing archive against the recorded SHA-256. The current verified archive is 19,167,613 bytes. Source: https://www.ia-cobotics.com/research-projects/ai-driven-sola-panel-inspection . Paper: https://doi.org/10.3390/s25030738 . The archive records CC BY 4.0; retain author attribution.

`node prepare.mjs` validates image and bounding-box files, identifies repeated exports, writes source provenance, and keeps one representative per source filename ID. There are 302 exported images and 137 canonical filename IDs. These are not 137 verified independent physical panels.

## Step 2. Freeze an automatic split

`node prepare-detection.mjs` combines exact SHA duplicates and orientation-invariant perceptual-hash candidates with distance <=6 into transitive groups. It retains original splits where possible and gives test precedence over validation, then training. No similarity group spans experiment splits.

The frozen experiment contains **87 training images, 22 validation images and 28 test images**, with respectively **334, 88 and 87 author-supplied boxes**. Classes are dust and bird droppings. Source images and labels are verified, copied and indexed automatically. The split fingerprint is stored in `data/experiments/detection_v1/split.json`. A rerun refuses a changed split under the same name.

This reduces obvious overlap but does not prove physical-panel or acquisition-site independence. Some source images were inspected qualitatively earlier. Describe the result as an exploratory same-source holdout experiment, not a blind external-site benchmark. The dataset has no separately established set of entirely clean negative panels.

## Step 3. Reproduce the legacy baseline

`node legacy-localisation.mjs` runs the existing synthetic-trained U-Net on all validation/test images without reading their labels as model input. It converts predicted components into boxes using fixed rules: raw-frame resize to 512, sigmoid threshold .5, four-neighbour components >=4 pixels. Original author boxes are used only for scoring. The method and weights hash are saved with the predictions.

This evaluates the old model as a **localisation baseline**. It is not a pixel-mask or percentage-area evaluation, and it is not the original optional rectification/TTA/ensemble workflow.

## Step 4. Fine-tune the real-data detector

The application remains JavaScript. Training uses a separate plain Python virtual environment (`.venv-train`) with CPU PyTorch, not Anaconda. The first run uses a public COCO-pretrained YOLO11n, adapted to the two existing stain classes. Existing author boxes supply supervision. Neither generated draft masks nor the optional manual annotation folder are used.

From this directory in PowerShell:

```powershell
& .venv-train/Scripts/python.exe -u train-detector.py --epochs 20 --name yolo11n_real_v1
```

The run fixes image size 640, seed 42, CPU, batch 4, AdamW initial learning rate .001 and patience 7. Images and boxes undergo joint augmentation. Validation selects checkpoints; training never reads the test split. Weights, training history, environment versions and hashes remain in `runs/yolo11n_real_v1/`.

This is the first bounded baseline, not a promise of production accuracy. A new experiment may test different augmentation or training duration using validation data. Do not select further changes based on the test score.

Pinned primary packages: torch 2.6.0+cpu, torchvision 0.21.0+cpu, ultralytics 8.3.228, numpy 2.2.6, opencv-python 4.11.0.86, scipy 1.15.3, onnx 1.17.0, onnxruntime 1.23.2. A complete installed-version lock is saved after setup. Official model documentation: https://docs.ultralytics.com/models/yolo11/ . Ultralytics licensing applies to the training software/model separately from the dataset licence.

## Step 5. Evaluate after model selection

```powershell
& .venv-train/Scripts/python.exe evaluate-detector.py --run yolo11n_real_v1
node compare-detection.mjs
```

The evaluator writes official two-class box precision/recall and mAP, per-class metrics, image-only predictions, timing and test overlays. Export uses ONNX opset 17 with fixed 640 input and raw outputs.

The shared JavaScript comparison collapses both systems to the same class-agnostic box-localisation task. It uses confidence-sorted greedy matching and 101-point interpolated AP at IoU .5 through .95. It selects the operating confidence separately for each model using **validation F1 only**, then applies that fixed confidence to the test predictions. AP uses the full retained confidence-ranked predictions. Different implementations and class definitions can produce slightly different mAP values, so do not mix the shared comparison and official two-class metrics in one unlabeled column.

A paired bootstrap over automated similarity groups gives an exploratory AP50-difference interval. It does not compensate for unknown physical-panel dependence or dataset selection. The dataset is small, and these limitations must appear in the dissertation.

Results: `runs/study_v1/RESULTS.md` and `comparison.json`. Evidence: `runs/yolo11n_real_v1/metrics.json`, `results.csv`, `test-overlays/`, `provenance.json`, `training-summary.json` and `weights/best.pt`.

## Step 6. Run the trained model from JavaScript

```powershell
node detect.mjs --image data/processed/images/ROI_1.jpg --out runs/js-example
```

The CLI runs the trained ONNX model, applies confidence filtering and class-aware NMS, and writes `detections.png` plus a JSON report. It does not ask for panel corners, strokes or labels. The source/model hashes and selected confidence are recorded. The class-agnostic validation-selected confidence is intended as an exploratory operating point, not a probability calibration or economic cleaning threshold.

## Step 7. Preserve the percentage-stain research question

Detection boxes identify where deposits occur. They include clean pixels and cannot be treated as exact stain masks. A real-pixel coverage error requires independent stain masks and a suitable panel-surface denominator. This experiment does not have those references, so it must not report validated real-image percentage accuracy, power loss or optimal cleaning decisions.

The immediate dissertation contribution is the measured synthetic-to-real gap and a reproducible adaptation/localisation comparison. The retained synthetic masks can support a separate corrected segmentation/coverage calculation experiment. Real-image coverage remains a subsequent segmentation task using suitable existing public pixel annotations, if obtainable.

## Candidate dataset decision

The Roboflow `solarsoilingml/solar_testing-vuejk` listing is not accepted as stain ground truth. Its indexed project classes appear to concern solar arrays (`solar_array`), and neither stain polygons nor suitable soiling semantics have been verified. A listing saying “instance segmentation” alone is insufficient. We have not represented its 297 images as stain masks or used them in this experiment.

## No annotation work for the student

All labels in this experiment come with the public archive. The student still reviews the research claims and university requirements and handles final submission. The scripts do not manufacture human approvals, or present automatic proposals as independent ground truth.
