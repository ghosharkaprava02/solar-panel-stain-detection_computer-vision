# YOLO11n real-data localisation baseline

## Intended use

Research demonstration of dust and bird-dropping localisation on RGB solar-panel crops. This detector does not produce pixel masks, validated stain-area percentages, electrical power loss or calibrated cleaning decisions. It remains an exploratory baseline with substantial errors.

## Data and training

Public authors' UAV-soiling dataset, DOI 10.3390/s25030738, archive metadata CC BY 4.0. 302 exports were reduced to 137 filename representatives. Exact/perceptual-similarity components were assigned entirely to one split, giving 87 train, 22 validation and 28 test images. There are 334 train boxes, 88 validation boxes and 87 test boxes. No newly drawn labels or machine-generated pseudo masks were used.

COCO-pretrained YOLO11n was adapted to dust/bird classes for 20 CPU epochs. Input 640×640, AdamW, initial learning rate .001, seed 42, batch 4. The best checkpoint uses validation fitness. Test images were not used by the training procedure. Full versions, hashes and options are in `runs/yolo11n_real_v1/provenance.json` and `args.yaml`.

## First experiment results

Official two-class test box mAP50: **39.53%**; mAP50–95: **16.69%**. Per-class AP50: dust **55.80%**, bird droppings **23.27%**. These are object-detection metrics, not image-classification accuracy or percentage-area error.

For a common task across architectures, the legacy synthetic-trained U-Net outputs were converted to component boxes and both systems were evaluated class-agnostically. Test AP50 was **0.13%** for legacy component boxes versus **34.47%** for the new detector. New-detector precision **33.02%**, recall **40.23%**, F1 **36.27%**, using confidence .10 selected on validation F1. Legacy confidence was selected independently on the same validation protocol. See `runs/study_v1/RESULTS.md` for definitions and uncertainty.

Official two-class metrics and the pooled class-agnostic comparison answer different questions. Do not mix them as if they were the same metric. Ultralytics' official per-class precision/recall summaries use its own curve conventions; the shared report's deployment confidence is selected on validation only.

## Export and implementation

PyTorch weights: `runs/yolo11n_real_v1/weights/best.pt`. ONNX: `best.onnx`, fixed input `[1,3,640,640]`, raw output `[1,6,8400]`, opset 17. JavaScript applies RGB /255 preprocessing, letterboxing, class-aware NMS on raw boxes and clipping afterward.

A square source-image smoke comparison produced six detections in both Python and JavaScript with minimum matched box IoU above .99999. This checks that export/postprocessing works for that sample; it is not comprehensive parity evidence for arbitrary image sizes. Recorded evidence: `runs/study_v1/onnx-parity.json`.

## Limits

- Automated similarity groups are not verified physical-panel/site identities. Independence and new-site generalisation remain unproven.
- Some source images were inspected qualitatively earlier. This is a small same-source study, not an untouched external benchmark.
- There is no separately established clean-panel-only negative test set.
- False positives on frames/reflections and missed small deposits remain. Do not use the model as a maintenance decision system.
- Image exports are stretched to 640×640 and may retain source augmentation. Original camera information is unavailable.
- Supplied boxes include clean pixels. Pixel-area accuracy and the cleaning-value interpretation require additional evidence.

Dataset attribution/licence and Ultralytics software/model licensing are separate. Preserve the authors' dataset credit and applicable model/software terms in dissertation and distribution.
