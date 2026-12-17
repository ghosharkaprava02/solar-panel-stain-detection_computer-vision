# SolarSight: solar-panel soiling and obstruction coverage

Master's computer-vision project by Arkaprava Ghosh, WCTE / IIT Madras and the University of Birmingham. Current research snapshot: 18 December 2026.

The working application predicts a binary deposit/obstruction mask and calculates `100 * positive pixels / assessed pixels`. It supports whole-image assessment and optional four-corner homography for one flat rectangular panel. Coverage is visible affected fraction, not electrical loss or an economically validated cleaning decision.

## Start the current application

Install Python 3.12 on Windows, clone this repository, then run from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup-project.ps1
powershell -ExecutionPolicy Bypass -File .\segmentation-study\start-solarsight.ps1
```

Open **http://127.0.0.1:4180**. Upload a close panel photograph, choose the optional **Real UAV panel coverage (research)** profile, and analyse the whole image or select four corners. Trained weights are included as verified binary parts: setup restores the original files without retraining. Setup downloads Python dependencies. No Anaconda or new manual stain annotation is needed.

Author photographs/masks and dataset ZIPs are not republished here. Built-in real-data examples and data-dependent tests require restoration from the original public sources. Ordinary image uploads work with the restored models. See [reproduction instructions](docs/REPRODUCIBILITY.md), [user guide](segmentation-study/USER_GUIDE.md), [research runbook](segmentation-study/RUNBOOK.md) and [data/model notices](segmentation-study/NOTICE_DATA_AND_MODELS.md).

## Recorded comparisons

| Experiment | Frozen validation choice | Held-out results and scope |
|---|---|---|
| Initial four-model comparison | U-Net/ResNet34 | 21 source-photo candidates: Dice 0.839, crop MAE 0.708 pp. ConvNeXt V2 has stronger descriptive test results but does not replace the validation winner. |
| Audited De-Solar UAV comparison | SegFormer-B0 with BCE/Dice plus area loss | 628 author-ROI-assisted test crops / 159 approximate similarity groups: equal-category/equal-group MAE 0.753 pp, Dice 0.834. Earlier complete Balanced: 7.301 pp, Dice 0.167. |
| Separate original-mask SoilingNet study | SegFormer-B0, seed 42 | 27 controlled-camera test photographs: full-photo MAE 0.874 pp, Dice 0.593. Shared DeepSolarEye origin limits independent field claims. |

UAV frame-weighted MAE is 0.966 pp, a different weighting from the primary 0.753 pp. Standard-loss SegFormer scores slightly better on the observed target test; area loss is not consistently beneficial. Global promotion guards fail, so the target profile remains optional research and the earlier Balanced default is preserved. Test results are not used to retrospectively choose a winner.

## Project contents

- [Current segmentation study](segmentation-study/): application, model implementations, data preparation, training, tests, frozen protocols, histories and per-image results.
- [JavaScript/ONNX prototype](stain-coverage-js/): four-corner inspection, geometry tests and exported U-Net inference.
- [Earlier real-image/detection experiments](solar-real-data/): acquisition, detection comparison and preliminary annotation/proposal experiments, retained as history rather than the final segmentation method.
- [Latest report](output/pdf/SolarSight_Masters_Project_Report_Final.pdf), [reviewed research paper](output/pdf/SolarSight_Research_Paper_Arkaprava_Ghosh_Reviewed.pdf), [presentations](output/presentations/) and [editable report sources](output/reports/).
- [Progress tracker](PROJECT_TRACKER.md), [study results](segmentation-study/STUDY_REPORT.md), [model card](segmentation-study/FINAL_MODEL_CARD.md), [experiment log](segmentation-study/EXPERIMENT_LOG.md) and [public snapshot manifest](PUBLIC_PROJECT_MANIFEST.json).
- `MODEL_ARTIFACTS.json` and `model-artifacts/`: exact original trained weights, including comparison checkpoints, restored and checked by `restore_repository_artifacts.py`.

The original root-level prototype files remain available. Their [original README](docs/ORIGINAL_PROTOTYPE_README.md) is archived for history; its earlier broad accuracy, hotspot and operational claims are not the current research findings. Use the audited study and reports above.

## Limits and attribution

The main UAV test measures author-assisted crops, not automatic full-scene module extraction or unseen-site accuracy. Related configurations may remain correlated. Reference coverage spans 0-19.66%; Dirt remains the weakest subset. Existing masks are author annotations, not student-drawn or predicted ground truth. The source pilot is mostly generated data from 84 families. Cleaning thresholds are illustrative and 3D surface measurement is future work.

The project used GPT assistance for implementation, experiment/evaluation scripts and report preparation. Third-party datasets, methods, model pretraining and software retain their own authorship and terms. This code/evidence publication does not relicense original datasets. The retained local-review records describe their historical preparation dates; this repository snapshot is the subsequent public code update.
