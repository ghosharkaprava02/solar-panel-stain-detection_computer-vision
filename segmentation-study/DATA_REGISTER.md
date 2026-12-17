# Data register

Checked 9 December 2026. Public availability, label suitability and independence are separate questions.

| Dataset | Labels and role | Decision |
|---|---|---|
| [Translucent author release](https://translucentdata.github.io/Tanslucentdata.github.io/) / [paper](https://doi.org/10.3390/electronics13244859) | Supplied stain masks; primarily generated image variants, 84 source families | Downloaded and audited. 42,840 pairs in the archive; sampled grouped pixel pilot uses 1,029 train, 14 validation and 21 test pairs. Source-photo appearance is not independent camera provenance verification. |
| [PVSDL publisher release](https://huggingface.co/datasets/asdmd/PVSDL_DATASET) | Filename clean/dirty labels, no stain masks | Downloaded 25 clean + 25 dirty test images at a pinned revision. External classification stress test only. Card declares MIT; individual-image provenance and site independence remain unverified. |
| [IA-Cobotics UAV soiling](https://www.ia-cobotics.com/research-projects/ai-driven-sola-panel-inspection) / [paper](https://doi.org/10.3390/s25030738) | Dust and bird-dropping boxes | Previously downloaded and used by the preserved YOLO detector. Not pixel ground truth for coverage. |
| [Robot-view reference-line dataset, V4](https://data.mendeley.com/datasets/gvjstpzf3w/4) | Structural line-instance annotations, including laboratory real soiling | Not used for stain-mask evaluation: its labels identify reference lines rather than dirt pixels. Potential future geometry/navigation work. |
| [PVsegmentation](https://imr.ciirc.cvut.cz/Datasets/PVsegmentation) | PV-module boundaries, not stain boundaries | Potential future panel-region training source. Not downloaded in this experiment and not counted as evaluated stain references. |
| Third-party dust-mask collections | Mixed manual/proposal masks with uncertain quality | Not accepted automatically as independent real pixel truth. A [public dataset audit](https://github.com/SenyuZ/solar-panel-soiling/blob/main/DATASET.md) reports inconsistent background/sky labels in one widely shared dust collection; that observation is a reason to inspect, not a substitute for our own validation. |
| Translucent paper's separate 100-image real test set | Claimed independent real evaluation in the paper | Not located/verified in the downloaded ZIP. It is not interchangeable with the ZIP's 84 unprefixed source-photo candidates. |

## Split and leakage evidence

`data/prepared_v2/manifest.json` records every prepared image, source family, capture day, native size, mask fraction and split. Its fingerprint is `79fcbbef5e180ef88fd8bd6ba901003a66d8a1ef3df87109fa8e896674f608d1`.

The additional `leakage-audit.json` found zero exact decoded source-image pairs crossing splits, zero exact binary-mask groups crossing splits, and zero external decoded-image matches against the 84 source candidates. DCT similarity nevertheless flags 37 cross-split image pairs. The eight closest pairs were visually reviewed in `similarity-review.jpg`: low-stain images share similar panel backgrounds while the supplied small stain masks differ. This does not prove independent panels or sites. The benchmark must be described as capture-date/family holdout within the source domain.

The archive inventory and SHA-256 are saved in `data/raw/archive-audit.json`. External source revision, individual download hashes and label convention are in `data/external_pvsdl/manifest.json`. Preserve source attribution. The paper's open-access licence alone does not establish rights to redistribute its separate archive.

## Real-clean-negative extension

The first 50-image PVSDL test exposed clean-image false positives. It is retained as a diagnostic and is not the final adaptation test. Before adaptation training, a separate cohort was frozen: 128 clean training images, 25 clean + 25 dirty validation images, and 50 clean + 50 dirty fresh test images. Its manifest is `data/adaptation_v1/manifest.json`, fingerprint `124347b55d433a12d666f7c39cf4c9a314dc77d5049f3f6b0043601a3cb5d33c`.

The clean training labels supply **weak all-zero stain masks**, conditional on the publisher's clean label being correct. They are not independently annotated pixel references. Dirty validation/test labels remain image-level labels. All 278 newly included images have no exact decoded image overlap with any of the original 1,064 prepared records. Diagnostic source filenames were excluded; the predeclared exact/close-perceptual rule found no further matches among accepted cohorts. This does not establish unseen-site independence or detect every possible crop/augmentation duplicate.

A validation-only preview (`validation-label-preview.jpg`) confirms varied full-scene views, stock/watermarked images, diffuse dust, writing in dust, bird droppings and reflections. This collection is not equivalent to the close-up source-camera mask images. Image-level labels alone cannot check the predicted soiling area.

## Final public-corpus screening and refinement

Pinned PVSDL corpus: 1,700 publisher images before automatic exact/very-close duplicate exclusions; final train 1,186, validation 254, test 255. The complete screening split fingerprint is f13cef5d31563286dc8df53d64b1a89b6a7fa8b42a0e6bb24bd07676c7621eb0. Its manifest records excluded files and previously evaluated test names. The previously unused test subset has only 45 cases, including nine dirty. This is not an unseen-site dataset.

The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice 0.8393, coverage MAE 0.708 pp. Publisher image-label test N=255: balanced accuracy 83.26%, specificity 85.82%, dirty recall 80.70% (TP 92, TN 121, FP 20, FN 22). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy 86.11%.

The optional Sensitive setting increases pooled source pixel recall from 93.07% to 95.72%, while precision decreases from 95.04% to 90.91% and coverage MAE rises to 1.091 pp. Balanced remains the default. Independent real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.

The compact academic review package includes frozen metadata and a few attributed demonstration/verification images, not the complete public image corpora. restore_frozen_data.py obtains the remaining original files and verifies checksums without changing labels or splits. Individual-photo rights remain distinct from dataset-card terms; no blanket commercial redistribution permission is asserted.

## Coverage-validation extension — 11 December 2026

New references use no newly drawn labels:

- Go et al. (2024), Electronics 13(24),4859, Figure 16: https://doi.org/10.3390/electronics13244859 . Article CC BY 4.0. Original PNG SHA-256 b3617d62ee612982ccc948e11528622cbda66df13aa3e5b6e3af3d618b9031a4; seven real-photo and existing-mask pairs in data/figure_reference_v1. Only photo row (a) and ground-truth row (b) are used; author model outputs are never references. Nearest-resized raster masks, threshold/border sensitivity and coordinates are recorded. No exact/close matches detected against 1,779 earlier images; site/crop independence not established. Seven selected examples are not the full 100-image real test.
- Smestad et al. RR2 v1: https://doi.org/10.17632/sss2jf7t9g.1 , CC BY 4.0. Eight naturally soiled solar-glass dark-field micrographs, expert area CSVs and original method files. 48 selected files verified by published SHA-256; data/microscopy_rr2/manifest.json fingerprint 6fd8c726c207d2cdf257ff17c24ddfe3f18395137b8a8f26de76334ce402a844. No macros executed. f is a fraction; ten available expert rows per image, median/range retained. Different modality from RGB panel photographs.
- Controlled coverage: 48 deduplicated publisher-clean backgrounds (32/8/8 from original train/validation/test). 17 rendered cases each, 544/136/136. Masks measure added digital support, not natural dust; base-clean labels are weak. Frozen manifest b22c04a024ab3f736ccbe0388113e1b341d84d44fe6db5cb0b42d803421a8c86. Earlier publisher class-test observation is disclosed; head fitting uses publisher-train only. Composites can be restored from frozen records without resplitting.

The original masks, image classes, rendered support, publication raster references, expert scalar measurements and consistency checks have distinct meanings. DeepSolarEye power loss, thermal panel outlines and unverified third-party pseudo-masks are not accepted as independent stain-area truth. See coverage-validation-protocol.json for stage history and amendments.

## Existing-mask real-image extension - 14 December 2026

De-Solar/SolarFormer++ author release [https://github.com/UARK-AICV/SolarFormerPlusPlus](https://github.com/UARK-AICV/SolarFormerPlusPlus), DOI10.1109/TIA.2025.3574675. Official solarPV.zip: 766,573,515 bytes, SHA-256 9713789620249a44ce915e2471b5089e9d91ec343a77173227332bbd1cd70be2. Type-specific pairs3,145; combined Multi_Model copies are not extra originals. Exact same-stem image/_Mask pairing and native geometry checked. Dirt/Droppings/Branch use1=panel,2=obstruction; Leaves/Paper use0=panel,1=obstruction;255=ignore. No new student annotation.

Retained target cohorts: 1,180 eligible training crops in482 groups;323 validation crops in160 groups;628 unchanged publisher-test crops in159 groups. Exclude1,014 training frames linked to test. Connections: exact decoded image, or same-category phash distance<=8 and normalized32x64 mask IoU>=0.85; transitive components. No included component crosses splits. Groups are approximate visual/configuration proxies, not verified independent sites/flights. Training takes one random target-group member per epoch plus121 SoilingNet-train originals and49 old source-train candidates. All1,180 frames are eligible, not necessarily all sampled in six epochs.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.

SoilingNet source: https://github.com/ThomasGust/SoilingNet , pinned87c4ed6b15db011f61a3b61f53236a4f973888fd. De-Solar code revision96b6980f44d1875f65ff70d25c98e770e11b2148. Crop/label hashes, source byte sizes and public IDs are retained. The metadata workbooks are read-only; no voltage measurements select the area model.
