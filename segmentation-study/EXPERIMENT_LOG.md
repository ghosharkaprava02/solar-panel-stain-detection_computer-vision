# Research record

## 9 December 2026 — public pixel segmentation study

The earlier synthetic U-Net and real-data YOLO detector are preserved. Detector boxes do not establish stained-pixel area. This study adds a separate supervised binary stain segmentation comparison.

1. Repaired the existing isolated training environment after its desktop-bundled Python base moved. No Anaconda installation. Saved installed versions in `requirements.lock.txt`.
2. Obtained the authors' Translucent archive (281,684,308 bytes). Recorded its SHA-256 and ZIP inventory in `data/raw/archive-audit.json`. Confirmed 42,840 image/mask pairs at 127×131 pixels, representing 84 source families with 510 variants each.
3. Inspected supplied masks and generated/source image examples. Converted author JPEG masks using grayscale >=128 and saved binary PNG. This is conversion of existing references, not newly invented pixel truth.
4. Identified 84 unprefixed source-photo candidates. Their names and appearance suggest source camera images, but original-camera provenance is not independently verified. The paper's separate 100-image real test collection was not found in the archive. Do not claim it was evaluated.
5. An initial setup audit found a greedy date expression capturing timestamps. Discarded that split before completed training metrics. Corrected it and froze `prepared_v2`: 49 train families (1,029 sampled pairs), 14 validation photos and 21 test photos, separated by capture date. Retained the discarded setup for traceability.
6. Model downloads through the default Hugging Face transport stalled. Switched to original public checkpoint URLs or a revision-pinned safetensors download. Verified finite segmentation outputs for all candidates. Unexpected classification-head keys for MobileNetV4 are expected because classification heads are omitted from the feature encoder; no silent random-backbone fallback is allowed.
7. Registered U-Net/ResNet34, SegFormer-B0, UPerNet/ConvNeXt V2-Atto and UPerNet/MobileNetV4. The fourth was declared before test scoring and runs separately with matched configuration. `merge_runs.py` checks configuration compatibility. The separate run finishes its own test while the core run continues training; the final choice applies the already fixed validation-only rule after both runs finish. No test score changes a setting or candidate.
8. Started a six-epoch CPU pilot, seed 42, 128×128 inputs. Different capacity/pretraining makes this a comparison of systems. Equal epoch budget does not imply equal convergence or equal compute. The core process reuses a seeded DataLoader generator across models, so their shuffle sequences differ deterministically; the separate fourth run begins its own generator. This limitation must be addressed in a final repeated-seed study.
9. Acquired a revision-pinned public external cohort of 25 clean and 25 dirty images from PVSDL's test split. Publisher filename labels are image-level references only. No external labels are used to select a model or pixel threshold. Near-duplicate/site independence is not established.
10. Added automated pixel scoring, per-image coverage error, a fixed illustrative inspection rule, an inference command that saves masks/overlays, a live status file, protocol tests and a completion helper. See `STATUS.md` and `runs/` for actual completion, rather than treating this log as proof that training has finished.

## Interpretation required in a dissertation

- Pixels can support the percentage of a supplied assessable crop. Whole-panel physical surface coverage requires validated glass boundaries and appropriate geometric correction.
- Pixel percentage alone is not irradiance-adjusted energy loss or an economically validated cleaning threshold.
- Source families and augmented examples are correlated. Capture-date separation does not establish physical-panel or new-site separation.
- Clean/dirty image labels cannot validate the area or boundary of a predicted mask.
- A single short pilot cannot establish a statistically reliable final architecture ranking. Preserve failures, external transfer scores and protocol limitations in the dissertation.

## Completion artifacts

`runs/pilot_v2/comparison.json`, `selection.json`, `external-classification.json`, `inspection-policy-agreement.json` and `STUDY_REPORT.md` are produced after all candidates finish. Check their existence and contents before quoting results. `PROJECT_TRACKER.md` is the project-level status record.

## 9 December 2026 — diagnostic-driven extension

The four-model pilot finished: U-Net was selected on validation Dice (0.7347). Its held-out source-photo Dice was 0.8393 and crop coverage MAE 0.708 pp. ConvNeXt V2 scored slightly higher on test Dice (0.8498), but test ranking did not change selection. Every system flagged all 25 clean external diagnostic images dirty under the fixed 0.5% frame-pixel rule; balanced accuracy was 0.5. These failures are preserved.

Registered `adaptation-protocol.json` after that diagnostic and before scoring any fresh test. Obtained 128 public clean training photos, a separate 50-image class-validation cohort and a fresh 100-image class test, excluding diagnostic filenames and checking decoded/perceptual overlap. Existing author masks supervise the positive source examples; clean image classes supply weak zero-mask training targets only. No dirty image-class label is converted into a positive stain mask.

Fine-tune the already selected architecture for three fixed epochs of balanced positive/clean batches. Freeze BatchNorm running statistics. Select among the baseline and adapted checkpoints by new validation balanced accuracy, constrained to keep source validation Dice within .05 of baseline. Retain the baseline if adapted candidates do not meet that rule. Fresh test results cannot change this choice. This is a selected-system extension, not an additional fair four-model comparison; current completion and outcomes are in STATUS.md and ADAPTATION_REPORT.md.

## 9 December 2026 — local demo responsiveness fix

The user reported the held-out example stuck on “Analysing locally”. An independent health request timed out while the Python process was idle. The original single-request HTTPServer could be blocked by an accepted browser connection that sent no request headers. Replaced it with ThreadingHTTPServer and a 30-second connection-read timeout. Model initialization/inference uses a single lock; overlapping predictions return a clear busy response. Added browser JSON deadlines covering both headers and body, with controls restored on failure.

Verification: an intentionally idle TCP connection no longer blocks health requests or real prediction; four JavaScript timeout/network tests pass; all six existing app integration checks pass. Reloaded the actual browser page and clicked the example: “Analysis complete”, predicted crop coverage 5.01%, supplied reference 5.63%. Model weights, splits and research metrics were unchanged.

## 9 December 2026 — final screening, geometry and submission extension

Completed the four-epoch diffuse-dust/weak-positive trial (128/256 inference) and standalone colour/texture study. Neither met its validation activation criteria. No rejected candidate replaced the original selected U-Net.

The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice 0.8393, coverage MAE 0.708 pp. Publisher image-label test N=255: balanced accuracy 83.26%, specificity 85.82%, dirty recall 80.70% (TP 92, TN 121, FP 20, FN 22). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy 86.11%.

The optional Sensitive setting increases pooled source pixel recall from 93.07% to 95.72%, while precision decreases from 95.04% to 90.91% and coverage MAE rises to 1.091 pp. Balanced remains the default. Independent real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.

Screening uses the frozen full publisher split, retaining test before validation/train when filtering exact/very-close duplicates (four train, one validation excluded). Data fingerprint: f13cef5d31563286dc8df53d64b1a89b6a7fa8b42a0e6bb24bd07676c7621eb0. Frozen encoder features are computed in eval mode; scaler/head fit only on train IDs. Gate selection C=.1, screening=.5, pixel=.4 passed source Dice/area guards. Sensitive blend=.25 and pixel cutoff=.25 passed its separate recall-oriented guards. Both searches locked settings before their paired final scoring. Full test prior observations and unused-subset imbalance remain explicit.

Rebuilt SolarSight with whole-image default, optional four-corner rectification, pointer/keyboard coordinate controls, raw-mask disagreement, two validated operating profiles, exact counts, saved assessments, evidence/help views and downloads. Added homography oracles, native deployment audit and six actual HTTP assessment tests; retained request-timeout/idle-connection regressions. Browser review identified and fixed oversized corner handles after hidden-view resizing by deferring/redrawing the canvas when its view becomes visible. Initial local HTTP checks under the restricted sandbox failed to access the loopback socket; authorized local-network reruns passed. This was an environment access issue, not a model failure.

Technical report, editable source, installation/user/research guides and a checksummed portable application are generated for review. They support a dissertation; university template/word count and formal submission declarations have not been provided. The previous detector and synthetic prototype remain preserved in the original workspace.

## Final runtime repair and package verification

During final verification, a desktop runtime update removed the older Python base referenced by the existing training virtual environment and stopped command sessions. The environment was upgraded in place to the current bundled Python 3.12.16, retaining Torch 2.6.0+cpu, scikit-learn 1.7.2 and the trained artifacts. Affected tests and the application were restarted. Source/model settings and thresholds were not retuned. The portable package uses a normal Python 3.12 installation and does not include a machine-specific virtual environment.

A final code review also corrected the legacy heuristic crop projection to use the same rectification geometry before projecting masks to original dimensions, added inverse-homography metadata, enforced the 8 MB limit on decoded API uploads, and kept canvas point handles crisp when low-resolution examples are enlarged. The geometry oracle exercises the legacy crop projection as well as the four-point transform.

## Coverage-validation extension — 11 December 2026

Completed sequence: public-source audit and protocol; RR2 acquisition/fixed comparisons; background-separated controlled rendering; 522,097-pixel HGB fit and 25-candidate validation search; rejected component and retained-model test; independently sourced publication-figure extraction/overlap audit/six frozen-system diagnostic; automatic stability audit; operational reporting refusal after the false-zero diagnosis; website/API verification and separate report.

No new annotation was drawn. No candidate passed activation safeguards. Controlled validation MAE 25.47 pp for Balanced versus the lowest candidate's 14.77 pp, but that candidate's source validation Dice fell to 0.600 and failed. Retained controlled-test MAE 29.92 pp (136 composites). Publication diagnostic N=7: Balanced forced-rule MAE 17.51 pp; raw SegFormer 6.44 pp and ConvNeXt V2 6.56 pp descriptive only, no test-selected promotion. RR2 N=8: primary Otsu MAE 5.80 pp against expert median. These are separate evidence layers.

Publication case figure16-06 has reference approximately 36.63%, raw U-Net 26.61%, screened forced count 0%. This motivated withholding disputed percentages, not substituting raw masks as truth. The rule's developmental origin and availability cost are retained. Orientation audit: 2/21 source and 25/32 class-labelled real cases flagged; a stable wrong case remains. Only 3/21 source references lie in orientation min/max, so this is explicitly not a confidence interval. Frozen JSON, source hashes and per-case results are under runs/published_figure_v1, runs/coverage_extension_v1, runs/microscopy_rr2 and runs/coverage_stability_v1.

## Existing-mask real-image extension - 14 December 2026

De-Solar/SolarFormer++ author release [https://github.com/UARK-AICV/SolarFormerPlusPlus](https://github.com/UARK-AICV/SolarFormerPlusPlus), DOI10.1109/TIA.2025.3574675. Official solarPV.zip: 766,573,515 bytes, SHA-256 9713789620249a44ce915e2471b5089e9d91ec343a77173227332bbd1cd70be2. Type-specific pairs3,145; combined Multi_Model copies are not extra originals. Exact same-stem image/_Mask pairing and native geometry checked. Dirt/Droppings/Branch use1=panel,2=obstruction; Leaves/Paper use0=panel,1=obstruction;255=ignore. No new student annotation.

Retained target cohorts: 1,180 eligible training crops in482 groups;323 validation crops in160 groups;628 unchanged publisher-test crops in159 groups. Exclude1,014 training frames linked to test. Connections: exact decoded image, or same-category phash distance<=8 and normalized32x64 mask IoU>=0.85; transitive components. No included component crosses splits. Groups are approximate visual/configuration proxies, not verified independent sites/flights. Training takes one random target-group member per epoch plus121 SoilingNet-train originals and49 old source-train candidates. All1,180 frames are eligible, not necessarily all sampled in six epochs.

Two architectures (U-Net/ResNet34, SegFormer-B0) and two objectives (standard0.5 BCE+0.5 Dice; same loss plus1.0 soft area-fraction L1). Input192, batch8, seed42, six epochs, AdamW0.0001/weight decay0.0001. Two frozen-encoder epochs with encoder batchnorm in eval mode, then four full fine-tuning epochs. Fixed validation grid0.2..0.7. Selection minimizes category-macro/group-balanced coverage error with Dice>=0.60 and a raw-U-Net non-degradation guard. All selection/promotion records precede test scoring. A validation winner is not replaced by a better descriptive test result.

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

Global default activation checks: targetCoverageGain15Percent=True, targetDiceGuard=True, sourceDiceGuard=False, sourceAreaGuard=True, publisherClassGuard=False. The original Balanced default and optional Sensitive profile remain preserved. The optional UAV research profile is available only after target eligibility and completed held-out evaluation; it has no inherited image-level screening head. A new-domain score does not silently erase failed old-domain guards.

Separate SoilingNet original-mask study:184 originals, all368 Git blob checksums verified;121/36/27 by held-out dates; two architectures/two seeds/twelve epochs. Validation-selected segformer_b0_seed42: full-photo test area MAE 0.874 pp and Dice 0.5925; earlier complete Balanced MAE 35.322 pp on the same27 photos. Only three test dates from the shared DeepSolarEye controlled-deposition setup; not independent multi-site field evidence. Its model failed global promotion safeguards and is not deployed as the new default.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.
