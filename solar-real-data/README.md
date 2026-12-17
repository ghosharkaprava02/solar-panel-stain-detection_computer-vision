# Real UAV solar-soiling study

**Current default: automatic training with existing public bounding-box labels.** See [AUTOMATIC_WORKFLOW.md](AUTOMATIC_WORKFLOW.md). The earlier mask editor remains an optional development tool; manual annotation is not required for the detection experiment. The older pixel-mask readiness gate does not apply to training a detector from the existing boxes.

This folder adds a real-data study alongside the existing `stain-coverage-js` prototype. The original prototype and model are retained. The implementation uses JavaScript and Node.js; Anaconda is not required.

## What exists now

- The authors' UAV-soiling archive, with provenance and SHA-256 audit.
- 302 exported JPEG images and 302 bounding-box label files; 137 source filename IDs (92 train, 22 valid, 23 test).
- 40 exact-image duplicate groups. These are counted on exported images, not on physical panels.
- 14 pairs flagged by orientation-invariant perceptual hashing, including four pairs spanning the supplied splits. These are candidates for visual review, not confirmed duplicate panels. Shared panel grids can produce false matches.
- 137 canonical representative images and contact sheets, with annotation errors checked. No malformed bounding-box label files were found.
- A deliberately varied 30-image pilot selected only from the original training IDs.
- Existing synthetic-trained ONNX model predictions on those 30 images, saved as qualitative diagnostics only.
- A local manual mask editor with source hashes, reviewer metadata, ignored pixels, immutable revisions and stale-save protection.
- Thirty machine-assisted training drafts with approximate surface boundaries and box-guided colour proposals. These are suggestions, not approved reference masks.

**A first box-supervised real-data detector has now been fine-tuned.** Its localisation experiment is described in [AUTOMATIC_WORKFLOW.md](AUTOMATIC_WORKFLOW.md). The supplied labels are boxes, not pixel masks, so real-pixel stain-percentage accuracy remains unverified. Source IDs are not verified independent physical panels. Augmented images and repeated views cannot increase the independent sample size.

## Source and licence

- Authors' dataset page: https://www.ia-cobotics.com/research-projects/ai-driven-sola-panel-inspection
- Paper: *Aerial Imaging-Based Soiling Detection System for Solar Photovoltaic Panel Cleanliness Inspection*, Sensors 25(3), 738: https://www.mdpi.com/1424-8220/25/3/738
- Roboflow version recorded inside the authors' archive: https://universe.roboflow.com/pvsoiling/soiling_dropping-2/dataset/14
- The archive metadata records CC BY 4.0. Preserve attribution when reusing or distributing these images.
- The exported images were resized to 640×640 with stretch. Training exports include geometric augmentations. Canonical selection removes repeated filename IDs but does not recover original full-resolution camera frames or camera calibration.

Raw download provenance is in `data/raw/uav_soiling/source.json`. Do not execute the archive's cache or NumPy files.

## Run

From this directory in PowerShell, with Node.js 20 or newer:

```powershell
node --test
node prepare.mjs
node baseline.mjs
node propose.mjs
node server.mjs
```

Open http://127.0.0.1:4175. To change port, set `$env:SOLAR_REVIEW_PORT='4176'` before starting. The API intentionally accepts the literal loopback address shown, rather than arbitrary hostnames.

The JavaScript tools reuse the installed, pinned `sharp`, `onnxruntime-node` and transitive `adm-zip` packages from the sibling `stain-coverage-js` project. Install that project's locked dependencies with `npm ci` if they are missing. The legacy baseline also requires its existing `models/stain_segmenter.onnx` file. Inference is CPU based. Fine-tuning uses the separate plain Python environment described in [AUTOMATIC_WORKFLOW.md](AUTOMATIC_WORKFLOW.md), without Anaconda.

`node status.mjs` reports reviewed/draft/unstarted pilot masks and the remaining experiment gates. A sandbox that blocks loopback connections must allow local networking for the API integration test and browser preview.

## Annotation protocol

The editor now loads an existing saved annotation first, or a machine draft if nothing has been saved. **Your task is to correct and verify, rather than draw every mask from scratch.** Saved annotations are never replaced by the proposal generator. To adjust a suggested boundary, click **Adjust boundary**, drag its numbered corners, then **Apply boundary**. You can also click four new corners. **Start blank** replaces the editor contents after confirmation but retains earlier saved revisions and assistance history.

Drafts use the original training boxes, local blue-glass appearance and RGB colour/brightness differences. Approximate visible-region quadrilaterals were chosen by the assistant from contact sheets. Red marks proposed stain; purple marks uncertainty. These thresholds are heuristic and are not calibrated probabilities. They can confuse grid lines, frames and reflections, miss diffuse dust, and miss deposits outside the supplied boxes. Some proposed regions cover only a subset of the panel. Inspect the full target and correct or reject the suggestions. No physical-panel identity or human approval is generated automatically.

When approving a machine-assisted draft, explicitly confirm that you inspected/corrected the suggestions as well as the boundary and all labels. Its proposal ID, method and source/mask hashes are retained through later revisions. Repainting or starting blank does not erase the prior assistance history. For reporting, call the resulting training labels **machine-assisted, human-reviewed annotations**. Record annotation agreement and limitations; do not call them independent manual ground truth.

Only the original-training pilot has generated proposals. For the final validation/test reference, use a separate annotation pass without displaying the evaluated model's predictions, and have an independent reviewer or repeat adjudication check ambiguous boundaries. Training proposals must not become evaluation reference masks automatically. Freeze group-separated splits before model tuning.

1. Inspect the source image. Select **one planar glass target**. Prefer a complete, fully visible rectangular panel. If the panel is cropped or the whole glass boundary is unavailable, label the scope **visible surface region**. Multiple panels or different planes must not be combined into a whole-panel coverage claim.
2. Set four corners in top-left, top-right, bottom-right, bottom-left order. Apply the boundary. The first application initializes its interior as clean, so every part must subsequently be inspected. This initialization is a drawing convenience, not verified clean ground truth.
3. Paint visible soiling as stain. Use uncertain/exclude for frames, rails, occlusion, ambiguous deposits, reflections and image regions that cannot be confidently judged. Shadows and dark cells are not automatically stains. The same rule applies to pale reflections. Diffuse dust can be ambiguous in RGB: exclude it when its boundary is not supportable, and record that limitation.
4. Zoom the browser if needed, reduce the brush radius for small deposits, and inspect the entire target. Use Show labels to compare against the source. The original boxes can be toggled for reference; never fill boxes as if every enclosed pixel were stain.
5. Record the physical-panel group. Use the same group for repeated views of a panel. Different panels from the same acquisition session/roof may also need a common higher-level group for an honest site/flight holdout. If identity is uncertain, save a draft and flag it in notes; do not invent independent identities from ROI filename numbers. Record excluded/unusable cases in notes and leave them drafts pending adjudication.
6. Record the target scope, reviewer and notes. Tick both review confirmations only after inspecting geometry and all labels, then Save reviewed. Review a subset independently a second time (ideally by another annotator) to quantify annotation variability.

Labels are **0 clean, 1 visible stain, 255 ignored** at the source image resolution. Everything outside the selected boundary is ignored. Earlier saves are kept under `data/annotations/ROI_x/<revision>/`; `latest.json` points to the current revision. Back up this folder. It is excluded from Git to avoid accidentally committing generated study data and reviewer information.

The optional model diagnostic is deliberately not used to initialize the reference mask. For the least biased pilot, finish manual labels before inspecting that diagnostic. The API tests create disposable fixtures in a temporary directory; they do not label real study images.

## What the percentages can mean

The baseline's `predictedSourceFrameFractionPct` counts model-positive pixels over the entire resized frame. It includes background and is **not** a panel surface-area percentage, cleaning recommendation or power-loss estimate.

For the subsequent evaluated method, map the reviewed planar rectangular glass target to a uniform surface grid using a homography. Resample categorical labels with nearest-neighbour interpolation. Compare prediction and reference only within the same valid surface mask; preserve ignored pixels. Report stained fraction among assessable surface area together with assessable-area completeness. If part of the glass is unknown, do not imply a known whole-panel percentage. Report uncertainty bounds or a qualified assessable-area result. Arbitrary quadrilaterals do not automatically establish a metric area parameterization: the four points must correspond to a physical planar rectangle (or a calibrated plane with known geometry).

The distortion introduced by the exported stretch can be absorbed by planar homography, but lost image detail cannot be recovered. Non-planar 3D area is a separate task requiring geometry; these images alone do not establish a general 3D surface measurement system. Visual coverage alone does not determine electrical power loss or an economically optimal cleaning threshold.

## Next experiment gates

1. Review the 30-image pilot, adjudicate ambiguous labels, and settle the annotation rules. Check label balance, complete-panel availability and annotation agreement. More images are useful only if labels and independent groups support the question.
2. Review perceptual candidates and physical panel/acquisition identities across the full collection. Inspect contact sheets (`data/audit/contact-*.jpg`) and candidates (`data/audit/perceptual_candidates.json`). Hash distance is only a review aid. Conservative grouping should keep related or uncertain views together.
3. Freeze and record a group-separated train/validation/test allocation before model selection. The pilot belongs to development/training. Do not automatically trust the author's supplied split. Create reviewed reference masks for separate validation and test images; do not inspect test model results while tuning.
4. Implement reproducible fine-tuning with pretrained weights and a clean baseline. Compare the retained synthetic-only model, real-data adaptation, and a simple image-processing baseline using identical held-out data. Fit thresholds only on validation data. Training augmentation follows the split and transforms images/masks jointly.
5. Report stain IoU/Dice, precision/recall, panel coverage MAE in percentage points, failure cases, inference time and group-aware uncertainty. Clean targets and all-ignore masks require explicit metric conventions. Avoid calling an aggregate pixel score evidence of cross-site generalization. The evaluation sample size is the independent panels/groups, not augmented patches or correlated video frames.
6. Write the dissertation around actual experiments and limitations; prepare a paper manuscript if the evidence supports a clear contribution. A small real-data pilot can support a bounded dissertation experiment, but publication quality and generalization cannot be guaranteed from this dataset count alone.

## Main artifacts

- `data/audit/preparation_report.json`: counts, source archive hash, pilot IDs and selection method.
- `data/audit/variant_manifest.json`: all exported image records and labels.
- `data/processed/manifest.json`: canonical source representatives and provenance.
- `data/audit/pilot-01.jpg`, `pilot-02.jpg`: pilot contact sheets.
- `data/diagnostics/baseline.json`: diagnostic predictions and model hash; no accuracy metrics.
- `data/annotations/`: manual masks and review histories after saves.
- `data/proposals/`: unreviewed draft masks, provenance, overlays and contact sheets; not counted as reviewed labels.

Preparation can be rerun deterministically on the same archive. It does not delete annotations. Replacing source images while retaining old annotations requires an explicit migration and source-hash check, rather than silently reusing labels.
