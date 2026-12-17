"""Refresh human-readable entry points from final saved research artifacts."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
def write(name,text):(ROOT/name).write_text(text.strip()+'\n',encoding='utf-8')
def append_once(path,marker,text):
    old=path.read_text(encoding='utf-8')if path.exists()else''
    if marker in old:old=old[:old.index(marker)].rstrip()+'\n'
    path.write_text(old+'\n'+marker+'\n\n'+text.strip()+'\n',encoding='utf-8')

def main():
    s=json.loads((ROOT/'runs/screening_v1/results.json').read_text());r=json.loads((ROOT/'runs/refinement_v1/results.json').read_text());b=s['results']['selected']['pairedSourcePixelTest'];c=s['results']['selected']['publisherImageTest'];u=s['results']['selected']['previouslyUnusedImageSubset'];a=r['results']['selected']['pairedSourcePixelTest']
    summary=f'''The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice {b['meanDice']:.4f}, coverage MAE {b['cropCoverageMAE_PP']:.3f} pp. Publisher image-label test N=255: balanced accuracy {100*c['balancedAccuracy']:.2f}%, specificity {100*c['specificity']:.2f}%, dirty recall {100*c['recall']:.2f}% (TP {c['tp']}, TN {c['tn']}, FP {c['fp']}, FN {c['fn']}). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy {100*u['balancedAccuracy']:.2f}%.

The optional Sensitive setting increases pooled source pixel recall from {100*b['pixelRecall']:.2f}% to {100*a['pixelRecall']:.2f}%, while precision decreases from {100*b['pixelPrecision']:.2f}% to {100*a['pixelPrecision']:.2f}% and coverage MAE rises to {a['cropCoverageMAE_PP']:.3f} pp. Balanced remains the default. Independent real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.'''
    write('README.md',f'''# SolarSight: solar-panel soiling coverage assessment

Working local application, four-model benchmark, public-data transfer experiments and dissertation-support evidence. Updated 9 December 2026. No new manual training annotation and no Anaconda are required.

## Run now

From this folder: `./start-solarsight.ps1`. Open http://127.0.0.1:4180 . This workspace reuses `../solar-real-data/.venv-train`. On another Windows computer, install Python 3.12 and run `./setup-solarsight.ps1` once, then the start script. [User guide](USER_GUIDE.md) includes the complete demonstration and interpretation.

The app defaults to the **entire uploaded image**. Optionally select **four corners of one flat rectangular panel**; it uses homography correction and reports the selected surface fraction. Points can be dragged or entered numerically. Results include overlay, binary mask, pre-screening mask, original-photo projection, saved assessment and JSON download. Selecting corners is optional interaction, not dataset annotation.

## Measured results

{summary}

## Submission files

- [Technical report, editable source](submission/TECHNICAL_REPORT.md); PDF is under the project root `output/pdf/`.
- [Research runbook](RUNBOOK.md), [user guide](USER_GUIDE.md), [final model card](FINAL_MODEL_CARD.md).
- [Original four-model report](STUDY_REPORT.md), [data register](DATA_REGISTER.md), [experiment log](EXPERIMENT_LOG.md), [current status](STATUS.md).
- Project-wide history: `../PROJECT_TRACKER.md`. Earlier U-Net/YOLO work is preserved separately in the original workspace.
- Portable ZIP and checksummed extracted copy: project root `output/submission/`.

## Scientific scope

Translucent supplies source masks but is primarily generated from 84 families; the source-photo candidates are not an independent real-site test. Public PVSDL images supply clean/dirty classes only. Four systems were trained for six epochs at 128 pixels with one seed; validation selects U-Net. ConvNeXt V2 has a higher descriptive test Dice but does not replace it by test selection. Rejected clean-negative, weak-positive and standalone colour/texture experiments remain documented.

Coverage is predicted visible area, not dust mass, opacity, electrical loss or a calibrated cleaning-cost rule. The 10% flag is illustrative. Four-corner geometry assumes the correct flat rectangle and negligible lens distortion. Universal accuracy on any solar photo, general 3D surfaces and publication readiness are not established.
''')
    write('RUNBOOK.md',r'''# SolarSight: execution and research reproduction

## Inference, no training required

On the existing workspace, run `./start-solarsight.ps1` from this folder. On a new Windows computer install Python 3.12, then run `./setup-solarsight.ps1` once and the start script. Alternatively use these commands directly (no execution-policy change or Anaconda):

```powershell
py -3.12 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-app.txt
./.venv/Scripts/python.exe serve.py --port 4180
```

The supplied checkpoints support offline inference after dependency installation. Open http://127.0.0.1:4180 . USER_GUIDE.md explains both modes, results and limits. Current workspace CLI:

```powershell
& ../solar-real-data/.venv-train/Scripts/python.exe predict.py --image YOUR_IMAGE.jpg --mode image --out runs/my-photo
& ../solar-real-data/.venv-train/Scripts/python.exe predict.py --image YOUR_IMAGE.jpg --mode four_points --corners '[[0.1,0.1],[0.9,0.1],[0.9,0.9],[0.1,0.9]]' --out runs/my-panel
```

Replace the four coordinates with the actual outer corners. `--profile sensitive` is optional. `--panel-crop` remains a legacy alias for crop mode. The old heuristic `--mode auto` is retained for compatibility, is not used in the default UI and has no independently validated panel-boundary accuracy.

## Restore public data

The compact submission supplies manifests and only a few demonstration/verification images. To train or evaluate the full cohorts, use a separate copy, install `requirements.lock.txt` with `--extra-index-url https://download.pytorch.org/whl/cpu`, then run `restore_frozen_data.py`. It downloads the pinned archive and publisher images, verifies SHA-256 and writes only within the study folder. Internet, disk space and public-source availability are needed. Restoring files does not change the splits. An existing manifest does not imply all image files are present.

The original archive hash and split fingerprint are in DATA_REGISTER.md. Full training uses existing author masks; public dirty image labels never become positive pixel masks. Capture-date/family separation is enforced, but panel/site independence is unverified.

## Reproduce the study

Preserve the submitted runs. A fresh experiment should use another project copy, archive that copy's original run outputs, and use separate run directories rather than overwrite the evidence. The following is the recorded stage order; substitute the chosen Python executable. Existing completed-result guards deliberately skip already completed stages.

1. `acquire.py`, `inspect_archive.py`, `prepare.py`: original authors' archive and frozen source pairs. `restore_frozen_data.py` is the path-preserving alternative when the frozen manifests are already supplied.
2. `acquire_mobile.py`, `check_models.py`: public pretrained encoder acquisition and finite output verification. Pretraining must never silently fall back to random weights.
3. `audit_split.py` and `python -m unittest test_protocol test_geometry -v`.
4. `benchmark.py --epochs 6`: U-Net, SegFormer and ConvNeXt V2 core study. `benchmark.py --epochs 6 --models upernet_mobilenetv4 --run mobile_v1`; then `merge_runs.py`. U-Net selection remains validation-only. Different deterministic loader sequences and one seed limit ranking claims.
5. `acquire_external.py`, `evaluate_external.py`: initial 25-clean/25-dirty diagnostic. This cohort later informs development and is no longer a pristine holdout.
6. `acquire_adaptation.py`, `adapt.py`, `adapt_report.py`: three-epoch clean-negative extension. No accepted candidate; baseline retained, fresh N=100 test balanced accuracy 50%.
7. `acquire_improvement.py`, `improve.py`: four-epoch procedural dust/weak-real-positive extension and resolution tests. None passes validation guards; no candidate is activated.
8. `train_pixel_model.py`: histogram gradient-boosted pixel component. Rejected as a standalone profile; its trained component remains available for the separately guarded refinement.
9. `acquire_gate.py`, `train_screening.py`: filtered publisher corpus, frozen MobileNetV4 embeddings, train-only scaler/logistic fit, validation selection and complete-system test. Accepted. Preserve gate-protocol.json and prior-test-use history.
10. `refine_mask.py`: fixed screening head, validation-only blend/threshold search. Accepted as optional Sensitive. Balanced remains the coverage default. Preserve refinement-protocol.json.
11. `verify_deployed.py`: actual native-image prediction on the same publisher test, no retuning. `submission_figures.py` generates scientific figures. `build_submission_report.py` needs ReportLab and pypdf in a document environment and writes the PDF plus editable report source.

Model-selection configurations are frozen in protocol JSON. Do not tune on a random demonstration photo or retitle earlier test results as new independent evidence. Four benchmark checkpoints and per-image metrics are under runs/pilot_v2. Negative trials, image-label results and sensitive tradeoffs remain separate from the matched four-model benchmark.

## Functional checks

Use the project Python environment, from this folder:

```powershell
python -m unittest test_protocol test_geometry -v
node --test test-request.mjs test-canvas-geometry.mjs
# With serve.py running:
python -m unittest test_assessment_api -v
python smoke_app.py
python test_idle_connection.py
```

Replace `python` with the virtual-environment executable if it is not on PATH. API tests support `SOLARSIGHT_TEST_URL` for a second server port. Native deployment audit requires restored publisher photographs. Package checksums are in PACKAGE_MANIFEST.json; package-validation logs record actual execution against the extracted application copy. A test passing is evidence of the checked function, not proof of real stain-area accuracy.
''')
    write('FINAL_MODEL_CARD.md',f'''# Final deployed model card

Date: 9 December 2026. Research prototype; user-selected panel geometry is optional.

{summary}

## Prediction chain

1. EXIF-oriented RGB photograph; whole image by default, or validated four-corner homography to one planar rectangle.
2. U-Net/ResNet34, 128 x 128 input, ImageNet normalization, original validation-selected checkpoint. Resize probability to native assessed image; threshold .4 in Balanced.
3. MobileNetV4-ConvSmall frozen ImageNet encoder at 224; train-only StandardScaler + balanced LogisticRegression C=.1. If image dirty score is below .5, suppress the final mask. Score is not calibrated confidence. Raw mask remains accessible and disagreement is exposed.
4. Sensitive additionally blends .75 neural + .25 colour/texture probabilities and uses pixel threshold .25. Colour features operate at max side 512 without upscaling. It is an optional recall tradeoff selected by validation guards.
5. Percentage uses exact final-mask counts divided by assessed pixels. A .5% presence rule is separate from the illustrative adjustable 10% review flag.

## Training and data

Four systems trained six epochs, seed 42, at 128 resolution. AdamW (.0003 learning rate, .0001 weight decay), half BCE/half soft Dice. Public Translucent source-family/date split: 49 training families (1,029 pairs), 14 validation and 21 test source-photo candidates. Primarily generated source release; independent camera provenance and site separation are unverified. Screening uses 1,186 publisher training photos plus 49 author-source training photos; 254 publisher validation images select its settings. Existing public class labels and author masks only. No new human annotation.

## Appropriate interpretation

Source-pixel scores are not independent real-area scores. The full publisher test has prior diagnostic/test history and is reported together with the small previously unused subset. The default model misses 22 of 114 dirty test photographs. A zero is not proof of cleanliness. Reflections, shadows, diffuse dust, bird droppings, watermarks, tiny stains and unfamiliar scenes can cause errors. Blank-image abstention is not full out-of-distribution detection.

Homography supports planar area fractions only with correct rectangular boundaries and negligible lens distortion. Whole-image fractions include backgrounds. Metric surface area, curved surfaces, 3D reconstruction, uncertainty calibration, power-loss prediction, cleaning economics, production deployment and universal arbitrary-photo accuracy are not established. All relevant model file hashes and geometry are included in assessment JSON.

## Traceability

Frozen metrics and per-case outputs: runs/pilot_v2, runs/screening_v1 and runs/refinement_v1. Post-selection native-image verification: runs/deployment-verification.json. Training package versions: requirements.lock.txt. Checkpoints are included; package checksums and source attribution are supplied. See DATA_REGISTER.md and EXPERIMENT_LOG.md for provenance, rejected experiments and history.
''')
    marker='## 9 December 2026 — final screening, geometry and submission extension'
    append_once(ROOT/'EXPERIMENT_LOG.md',marker,f'''Completed the four-epoch diffuse-dust/weak-positive trial (128/256 inference) and standalone colour/texture study. Neither met its validation activation criteria. No rejected candidate replaced the original selected U-Net.

{summary}

Screening uses the frozen full publisher split, retaining test before validation/train when filtering exact/very-close duplicates (four train, one validation excluded). Data fingerprint: f13cef5d31563286dc8df53d64b1a89b6a7fa8b42a0e6bb24bd07676c7621eb0. Frozen encoder features are computed in eval mode; scaler/head fit only on train IDs. Gate selection C=.1, screening=.5, pixel=.4 passed source Dice/area guards. Sensitive blend=.25 and pixel cutoff=.25 passed its separate recall-oriented guards. Both searches locked settings before their paired final scoring. Full test prior observations and unused-subset imbalance remain explicit.

Rebuilt SolarSight with whole-image default, optional four-corner rectification, pointer/keyboard coordinate controls, raw-mask disagreement, two validated operating profiles, exact counts, saved assessments, evidence/help views and downloads. Added homography oracles, native deployment audit and six actual HTTP assessment tests; retained request-timeout/idle-connection regressions. Browser review identified and fixed oversized corner handles after hidden-view resizing by deferring/redrawing the canvas when its view becomes visible. Initial local HTTP checks under the restricted sandbox failed to access the loopback socket; authorized local-network reruns passed. This was an environment access issue, not a model failure.

Technical report, editable source, installation/user/research guides and a checksummed portable application are generated for review. They support a dissertation; university template/word count and formal submission declarations have not been provided. The previous detector and synthetic prototype remain preserved in the original workspace.''')
    append_once(ROOT/'DATA_REGISTER.md','## Final public-corpus screening and refinement',f'''Pinned PVSDL corpus: 1,700 publisher images before automatic exact/very-close duplicate exclusions; final train 1,186, validation 254, test 255. The complete screening split fingerprint is f13cef5d31563286dc8df53d64b1a89b6a7fa8b42a0e6bb24bd07676c7621eb0. Its manifest records excluded files and previously evaluated test names. The previously unused test subset has only 45 cases, including nine dirty. This is not an unseen-site dataset.

{summary}

The compact academic review package includes frozen metadata and a few attributed demonstration/verification images, not the complete public image corpora. restore_frozen_data.py obtains the remaining original files and verifies checksums without changing labels or splits. Individual-photo rights remain distinct from dataset-card terms; no blanket commercial redistribution permission is asserted.''')
    append_once(ROOT.parent/'PROJECT_TRACKER.md','## Final extension — 9 December 2026',f'''{summary}

| Completed extension | Evidence |
|---|---|
| Four-epoch weak-positive/diffuse trial and resolution audit | Rejected by validation; runs/improvement_v2 |
| Trained colour/texture component | Rejected standalone; runs/pixel_model_v1 |
| Accepted real-image screening | runs/screening_v1/results.json; 1,186 train + 49 source train, 254 publisher validation |
| Optional recall-oriented refinement | runs/refinement_v1/results.json; Balanced remains default |
| Full-image and optional four-corner website | segmentation-study/web; homography, draggable/numeric points, masks, raw disagreement, saved assessment, evidence/help |
| Verification | Nine protocol/geometry tests, eight JavaScript tests, six HTTP assessment test methods, six smoke checks and idle-connection regression pass; native deployment audit saved separately |
| Submission support | Technical report PDF in output/pdf; editable report source in segmentation-study/submission; guides and portable package in output/submission |

Earlier table rows describe the experiments at that time. This final extension supersedes the old app/transfer status without erasing its failures. Independent real-photo pixel-area validation, repeated-seed architecture ranking, calibrated cleaning economics and general 3D work remain unresolved. University-specific dissertation formatting/requirements remain pending.''')
    write('STATUS.md',f'''# Current project status

Updated 9 December 2026. All planned local training stages have finished; this file is no longer an epoch monitor.

{summary}

Completed: four-model pilot; clean-negative, weak-positive and standalone pixel-model trials (rejected); accepted screening; optional sensitivity refinement; full-image/four-corner application; protocol, geometry, JavaScript and live API checks. Final submission assembly and its evidence are under output/submission in the project root. See README.md, FINAL_MODEL_CARD.md and PROJECT_TRACKER.md for the authoritative current scope.
''')
    write('NOTICE_DATA_AND_MODELS.md','''# Third-party data and model notice

SolarSight is supplied for local academic review with source attribution. Public availability is not a blanket permission to relicense photographs or models.

- Translucent author data: https://translucentdata.github.io/Tanslucentdata.github.io/ ; paper https://doi.org/10.3390/electronics13244859 . The compact package includes one attributed benchmark image/mask pair. Original archive rights must be checked separately; article CC BY does not automatically license the archive. The restoration script downloads the original release rather than republishing it.
- PVSDL: https://huggingface.co/datasets/asdmd/PVSDL_DATASET , revision adb5be58b27d58f3631496df187817380b0b75de. Publisher card declares MIT. Individual-image provenance was not independently verified. The real-dust example retains its existing stock-photo watermark; it must not be represented as the student's original image. A clean verification photo is included solely for academic testing. Do not remove source watermarks.
- MobileNetV4 public encoder: timm/mobilenetv4_conv_small.e2400_r224_in1k, revision 331fb803779522b685cf942e15f914fb6741c1eb; source model card declares Apache-2.0. Source and SHA-256 are retained in .cache/mobilenetv4/source.json.
- U-Net, SegFormer, ConvNeXt V2, UPerNet and MobileNetV4 methods are attributed in the technical report. Models are implemented through segmentation-models-pytorch and timm. Their package/model licences and ImageNet pretraining terms remain separate. Check upstream terms before public redistribution or commercial deployment.

The report contains figures computed from saved local experiments and a clearly labelled artificial geometry oracle. It does not claim dataset or model ownership. No external publication or public upload of this package was performed.
''')
    print('Updated entry points, model card, guides, data register and project tracker.')
if __name__=='__main__':main()
