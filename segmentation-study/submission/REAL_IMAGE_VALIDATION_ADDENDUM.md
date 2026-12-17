# Real-Image Validation of Solar-Panel Stain and Obstruction Coverage

Arkaprava Ghosh | Walmart Center for Tech Excellence (WCTE)

Master's project - real-data addendum | 14 December 2026

## Completed extension

This study adds existing author masks from a substantially larger public UAV release, without asking the student to annotate images. The target is visible contamination or obstruction fraction: stain/obstruction pixels divided by every pixel in the explicitly assessed panel crop. This is a computer-vision area measurement, not an electrical-loss or cleaning-cost model.

| Evidence | Completed use | Interpretation |
| --- | --- | --- |
| De-Solar [1] | 3,145 type-specific original image/mask pairs audited; 1,014 training frames related to publisher test excluded. | A real UAV, author-ROI-assisted panel-crop benchmark; residual sequence/configuration correlation remains. |
| Retained UAV cohorts | 1,180 eligible training crops / 323 validation / 628 test; 482 / 160 / 159 approximate similarity groups. | Whole groups remain separated; correlated frames do not receive independent uncertainty weight. |
| Model/coverage comparison | U-Net and SegFormer; standard versus area-aware loss. All choices locked on validation before native test scoring. | Matched before/after systems on the same masks and assessed regions; no test-selected promotion. |
| SoilingNet [2] | 184 existing original camera pairs; 121 / 36 / 27 by capture day. Two architectures, two seeds. | Additional controlled-deposition source evidence, sharing DeepSolarEye origin with the earlier study. |

Measured outcome. The validation-selected UAV system has test category-macro, group-balanced coverage MAE 0.75 percentage points and foreground Dice 0.834. The earlier complete Balanced system scores 7.30 pp and 0.167 on the same 628 cropped photographs.

The new target profile is optional and labelled as research. Global deployment guards and any failures are reported separately. Earlier checkpoints, reports and submission archives are preserved. Large image count does not establish independent installations, natural material provenance or arbitrary-photo accuracy.

# 1. Data provenance, masks and assessed geometry

De-Solar is released by the SolarFormer++ authors at the University of Arkansas [1]. The public solarPV.zip was downloaded through its anonymous shared-file route. File size: 766,573,515 bytes; SHA-256 is recorded in the source manifest. ZIP CRC checks pass. The downloaded type-specific release contains 3,145 pairs; the repository describes over 3,500 images overall. The combined Multi_Model folder repeats the collection and is not counted as extra originals.

| Folder | Clean panel label | Positive label | Ignored |
| --- | --- | --- | --- |
| Dirt / Droppings / Branch | 1 | 2 | 255 |
| Leaves / Paper | 0 | 1 | 255 |

A uniform grayscale threshold would misread these labels. Each image is paired with its exact same-stem _Mask file, checked for native geometry and allowed class values. Existing reference labels are remapped by folder; no model-generated pseudo-mask is used as independent truth.

The original masks contain ignored pixels (255), often near frame borders. To keep the app calculation and test denominator consistent, preparation derives the largest centred, approximately aspect-preserving rectangle containing no ignored pixel, using only the existing validity mask. This is supervised ROI assistance, not an automatically validated panel detector. Cropping can remove edge deposits. Median retained source-image area is 87.86%; median retained source positive pixels is 98.03%. All crop coordinates and retained proportions are recorded.

![Figure 1. Type-specific source pairs and the retained study cohorts. Combined-folder copies are excluded from the original-pair count.](real-data-figures/uav-data-audit.png)

In the 628 test crops, one source-positive leaf image loses its entire labelled deposit through validity-only cropping; it remains in the evaluation, with a clean assessed subregion. There are 24 reference-clean test crops in total. This is explicitly a subregion benchmark: a zero in the crop does not imply the original module is clean. The quantity validated is projected pixel fraction, not automatically whole-module coverage. Four-corner homography requires correct rectangular boundaries and negligible lens distortion; square metres and hidden surface are not recovered.

# 2. Split integrity and repeated-frame limitations

The author test membership is preserved. Exact decoded crops, or same-category pairs with 63-bit perceptual distance at most eight and normalized 32 x 64 positive-mask IoU at least 0.85, form transitive connected components. Training members of test-related components are excluded, not moved into the test set. Remaining whole groups are assigned to training or validation with a fixed seed and a 20% validation target per category.

| Category | Train crops | Validation | Test crops | Test groups |
| --- | --- | --- | --- | --- |
| Dirt | 275 | 76 | 100 | 20 |
| Droppings | 263 | 81 | 99 | 5 |
| Branch | 574 | 148 | 196 | 82 |
| Leaves | 32 | 8 | 101 | 17 |
| Paper | 36 | 10 | 132 | 35 |

There are no included similarity components crossing training/validation/test. Detected matches are not a proof that every repeated obstruction configuration was found. Source metadata contains frames only fractions of a second apart. The numeric model-release crops do not provide a verified mapping to original capture sessions. The separate cropped archive has fold folders, but these are not assumed to be independent flights or physical panels.

This is therefore a held-out release/crop benchmark with explicitly limited independence. It is not a test on 628 independent solar farms. A cluster-resampling interval uses the 159 approximate components, with categories stratified, and must remain descriptive because residual configuration dependence may persist. Full counts and edge lists are retained in the split audit.

## No new annotation

All masks pre-exist in the public author releases. The student is not asked to brush, outline, approve or repair stains. Automatic class remapping, label-validity cropping, duplicate screening and augmentation do not create an independent new field reference. Paper, branches and leaves are included as maintenance obstructions; separate dirt and droppings results preserve the narrower stain interpretation.

# 3. Training, area loss and validation-only selection

The two architectures start from separate copies of their earlier source-trained checkpoints. Input is 192 x 192, batch size eight, seed 42, six epochs and AdamW (learning rate 0.0001, weight decay 0.0001). The encoder is frozen with its batch-normalization layers in evaluation mode for two epochs; the remaining four fine-tune all layers. Training augmentation applies joint flips/right-angle rotations and modest RGB brightness variation after splitting.

Each target training group contributes one randomly chosen member per epoch. All 1,180 retained frames remain eligible, but this does not mean every frame is sampled. Auxiliary training adds only 121 SoilingNet training originals and 49 earlier source-training candidates; previous validation/test dates are excluded. Weak all-zero masks inferred from image-class labels and generated variants are not added to this fit.

Standard loss is 0.5 binary cross-entropy + 0.5 soft Dice. The area-aware ablation adds the absolute difference between the per-image soft foreground fraction and training-mask fraction, with weight 1.0. Area error alone can be small for a misplaced mask, so validation selection also requires category-macro, group-balanced Dice of at least 0.60 and no worse than the original raw U-Net minus 0.02.

![Figure 2. Checkpoint/threshold selection uses validation only. All four fixed candidates complete their comparisons before target test predictions.](real-data-figures/uav-validation.png)

| Default-deployment validation check | Passed |
| --- | --- |
| targetCoverageGain15Percent | Yes |
| targetDiceGuard | Yes |
| sourceDiceGuard | No |
| sourceAreaGuard | Yes |
| publisherClassGuard | No |

Thresholds 0.2-0.7 are compared on validation. The primary error weights categories equally and groups equally within each category. Earlier source-mask and publisher image-class validation safeguards decide global promotion separately from target eligibility. A failure is retained and disclosed; the target-specific research profile does not silently inherit a broad-field accuracy claim.

# 4. Matched real UAV test results

The validation-selected UAV system has test category-macro, group-balanced coverage MAE 0.75 percentage points and foreground Dice 0.834. The earlier complete Balanced system scores 7.30 pp and 0.167 on the same 628 cropped photographs.

Area loss does not consistently improve held-out performance: standard SegFormer has slightly lower test MAE, while the U-Net area-loss variant is worse. The validation-selected system remains fixed. The deployment audit finds 578/628 earlier Balanced results would be withheld; its table entry measures forced-rule masks, not selective reportable accuracy.

| System | MAE (pp), group macro | Dice, group macro | MAE (pp), frames |
| --- | --- | --- | --- |
| U-Net standard loss | 0.73 | 0.846 | 0.86 |
| U-Net + area loss | 1.56 | 0.801 | 1.82 |
| SegFormer standard loss | 0.73 | 0.841 | 0.91 |
| SegFormer + area loss * | 0.75 | 0.834 | 0.97 |
| Earlier complete Balanced | 7.30 | 0.167 | 7.45 |
| Earlier raw U-Net | 22.64 | 0.262 | 21.60 |
| Earlier raw SegFormer | 29.20 | 0.261 | 29.66 |

* denotes the validation-selected system, not whichever system has the best test outcome. Each system uses its frozen threshold. Earlier Balanced is scored using forced-rule mask counts across the full cohort; disputed suppressed percentages would be withheld in the UI. Availability is separate. Area error, overlap, bias and error percentiles are retained; image-class accuracy is not substituted for area metrics.

![Figure 3. Matched test comparison. Scatter panels use one fixed representative per similarity group; all 628 cases remain in the saved per-image results.](real-data-figures/uav-area-scatter.png)

Selected-system overall frame-weighted signed bias: -0.91 pp; 90th percentile absolute frame error: 3.93 pp. A percentage point is an absolute difference: 12% predicted versus 10% reference is a 2 pp error. Coverage is stain/obstruction pixels divided by assessed pixels, multiplied by 100. It does not measure material thickness, transparency, dust mass or power loss.

# 5. Inspecting author-reference examples

![Figure 4. Photo, existing binary reference and selected-system overlay for the median-reference test case in each category. Source: De-Solar/SolarFormer++ authors [1]; project modifications are validity crops and overlays. Examples are not selected by prediction success.](real-data-figures/uav-examples.png)

| Category | Test crops / groups | Group MAE (pp) | Group Dice |
| --- | --- | --- | --- |
| Branch | 196 / 82 | 0.31 | 0.804 |
| Dirt | 100 / 20 | 2.50 | 0.731 |
| Droppings | 99 / 5 | 0.28 | 0.804 |
| Leaves | 101 / 17 | 0.38 | 0.906 |
| Paper | 132 / 35 | 0.31 | 0.927 |

These photographs were acquired with cameras, not rendered stains. The collection nevertheless has repeated controlled configurations and limited source diversity. The author class name Droppings is retained; natural material provenance is not independently established. Fine dust films, glare, shadows, unrepresented cameras and distant wide arrays remain transfer risks.

# 6. Separate controlled-camera evidence and limits

SoilingNet provides 184 original DeepSolarEye photographs with existing eight-class masks [2,3]. Only originals are downloaded; 1,104 augmented copies and the authors' augmentation-before-split evaluation are not reused. Capture-day assignments from the earlier study give 121 train, 36 validation and 27 test photographs. Two architectures and two seeds are fine-tuned for twelve epochs. All original Git blob checksums and label channels are checked.

| Frozen source-camera system | N | Full-photo MAE (pp) | Dice |
| --- | --- | --- | --- |
| U-Net seed 42 | 27 | 0.76 | 0.548 |
| U-Net seed 2026 | 27 | 1.19 | 0.565 |
| SegFormer seed 42 | 27 | 0.87 | 0.593 |
| SegFormer seed 2026 | 27 | 0.66 | 0.608 |
| Earlier complete Balanced | 27 | 35.32 | 0.134 |
| Earlier raw U-Net | 27 | 42.43 | 0.064 |
| Earlier raw SegFormer | 27 | 87.99 | 0.051 |

The validation-selected source-camera system has test MAE 0.87 pp. This is a separate task with a full photograph denominator, not the De-Solar panel-crop denominator. Only three capture days form its test set. It shares the original DeepSolarEye camera/setup with Translucent, so it is not an independent field-site test.

## Dissertation interpretation

The strongest measured extension is the matched existing-mask UAV comparison. Present every sample size, crop assumption, class mapping and group limitation beside the score. Do not compare the older seven-figure-reference error directly with the new score: datasets and reference definitions differ. A low area error does not establish a correct mask without overlap metrics. The new source-camera study likewise does not validate arbitrary real-panel photographs.

Orientation agreement remains a sensitivity diagnostic, not a confidence interval. The earlier screening/segmentation disagreement refusal is preserved. The UAV research profile has no inherited clean/dirty screening head; a zero is a model prediction, not proof of a clean panel. The adjustable cleaning flag remains illustrative. Multi-site testing, complete source-session mapping, calibrated uncertainty and physically measured cleaning economics remain further research.

# 7. Reproduction, verification and sources

Frozen acquisition/preparation scripts, source hashes, protocols, training histories, selection records and per-image results accompany the project. acquire_soilingnet.py and prepare_soilingnet.py restore the 184 original source pairs. acquire_desolar.py, inspect_desolar.py and prepare_desolar.py restore/audit the author UAV archive. train_soilingnet.py and train_desolar.py perform their fixed training/selection stages; --train-only locks choices before final test scoring. Completed-run guards preserve evidence. New experiments should use a separate research copy and new run folders.

Scientific invariant tests cover all 3,145 native UAV mask mappings, ignored borders, crop geometry, group separation, exact denominator arithmetic and macro weighting. Source-camera tests verify all 368 original file checksums and date separation. The live API is checked separately for the optional profile, reference-mask counts, four-corner geometry, saved-reference restoration and frozen held-out parity. Verification records and actual logs are supplied; a local portable-copy test is not a fresh-machine dependency-install certification.

The GUI labels the target-specific UAV profile as research and displays its framing limitations. The ordinary Balanced and Sensitive profiles remain available with their earlier evidence. Source data are acquired from author public links; no new student annotation or paid API is required. Source-image and annotation redistribution rights are not silently inferred from download availability. Preserve attribution and obtain appropriate terms before a public dataset redistribution.

An observed host interruption occurred during training. Wall-clock epoch/training durations include the interruption and are not fair CPU-efficiency benchmarks. It did not change training choices, split membership or held-out evaluation rules.

## References

[1] Duran et al. SolarFormer++: Multi-scale Transformer for Solar PV Profiling and Obstruction Localization for Degradation Mitigation. IEEE Transactions on Industry Applications (2025). DOI: https://doi.org/10.1109/TIA.2025.3574675 . Author code/data: https://github.com/UARK-AICV/SolarFormerPlusPlus . Public archive supplied through the author-linked University of Arkansas Box folder.

[2] ThomasGust/SoilingNet. Existing original eight-class segmentation masks. Pinned commit: 87c4ed6b15db011f61a3b61f53236a4f973888fd. https://github.com/ThomasGust/SoilingNet . Author documentation explains the controlled materials and limitations of its earlier evaluation; this study does not adopt those reported accuracies.

[3] Mehta et al. DeepSolarEye: Power Loss Prediction and Weakly Supervised Soiling Localization via Fully Convolutional Networks for Solar Panels. WACV 2018, pp.333-342. https://deep-solar-eye.github.io/ . Original images have measured power-loss labels; SoilingNet supplies the separately produced masks. Power loss is not area percentage.
