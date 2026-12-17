# Validating Solar-Panel Soiling Coverage Without New Manual Annotation

Arkaprava Ghosh | Walmart Center for Tech Excellence (WCTE)

Master's project - validation addendum | 11 December 2026

## Question and completed extension

The project estimates stain pixels and their percentage in a photograph or a perspective-rectified panel region. This extension asks how that percentage can be checked without asking the student to draw new masks. It combines existing published references, a controlled image-generation study and automatic sensitivity diagnostics. Their evidence scopes are kept separate.

| Evidence | Completed work | What it establishes |
| --- | --- | --- |
| Real-panel figure references | Seven existing photo/mask pairs extracted automatically from an open-access paper; six frozen systems scored. | A limited approximate real-panel comparison. Author selection, correlation and rasterisation prevent a representative field-accuracy claim. |
| Controlled RGB photographs | 816 composites: 544 train, 136 validation, 136 test; exactly counted digital support on 48 public photographs. | Rendered-support error under weak clean-background assumptions; not natural-soiling accuracy. |
| Independent real-glass measurements | Eight dark-field micrographs and published expert area tables retrieved and checksummed. | Agreement of a separate fixed particle-thresholding method with uncertain expert measurements; not RGB U-Net validation. |
| Per-upload reliability checks | Four orientations tested; moving masks, changing area and screening disagreement flagged. | Sensitivity to known transformations, not a calibrated confidence interval. |

The newly trained pixel component did not pass its preregistered validation guards and was rejected. Neural checkpoints and the screening head are unchanged. The interface now withholds a percentage when screening suppresses a substantial raw stain mask, instead of displaying the disputed result as 0%. The earlier 9 December report and submission archive are preserved.

Conclusion: the project now has a limited real-panel reference comparison, a reproducible coverage stress test and clearer refusal behaviour. Broad stain-area accuracy on arbitrary real photographs remains unestablished. No new user-drawn annotation was created.

# 1. Existing real-panel references: method and results

Go et al. [1] publish Figure 16 with real solar-panel photographs in row (a) and existing ground-truth masks in row (b). The original figure was downloaded under the article's CC BY 4.0 terms. A deterministic layout extractor detects six content bands and seven image columns. Only the first two bands are used as input/reference pairs; author model outputs in rows (c)-(f) are never used as truth.

Detected cells are approximately 336-338 pixels wide, with photo and mask bands of different heights. Masks are aligned to the photo using nearest-neighbour resizing. Foreground is the displayed mask at grayscale >=128. Reference sensitivity is also recorded for cutoffs 64/128/192 and border trims 0/1/2 pixels. These ranges describe figure-reproduction sensitivity, not statistical confidence.

| Frozen system | N | Approx. Dice | MAE (pp) | Bias (pp) |
| --- | --- | --- | --- | --- |
| U-Net / ResNet34, raw | 7 | 0.848 | 13.71 | -13.71 |
| SegFormer-B0, raw | 7 | 0.900 | 6.44 | -2.62 |
| UPerNet / ConvNeXt V2, raw | 7 | 0.898 | 6.56 | -3.14 |
| UPerNet / MobileNetV4, raw | 7 | 0.834 | 14.73 | -12.13 |
| Deployed Balanced, forced rule | 7 | 0.729 | 17.51 | -17.51 |
| Deployed Sensitive, forced rule | 7 | 0.755 | 12.57 | -6.31 |

![Figure 1. Existing raster-reference comparison. The intervals show sensitivity to reference extraction, not confidence limits. All six model settings were fixed before this diagnostic.](coverage-figures/published-real-panel-results.png)

Exact decoded and close perceptual checks found no matches against 84 source candidates and 1,695 included publisher photographs (1,779 comparisons per extracted pair). This does not prove unseen-site independence. The seven author-selected examples can be correlated and are not a random field sample. They are not the paper's full 100-image external test set.

SegFormer and ConvNeXt show lower descriptive area errors here. Their difference is small relative to reference sensitivity, so no winner or statistical superiority is claimed. No model, cutoff or calibration is selected using these seven outcomes. The original validation-selected deployment is retained.

# 2. Inspecting the published examples

![Figure 2. Published photographs, existing raster references and frozen Balanced outputs. Rows are selected by low, median and high reference coverage, not by prediction success. Source photographs/reference masks: Go et al. [1], Figure 16, CC BY 4.0. Model overlays are computed in this project.](coverage-figures/published-pairs.png)

The low-reference example, figure16-06, has an approximate published reference of 36.63%. Its raw U-Net mask covers 26.61%, but image screening suppresses it to a forced-rule count of 0%. This identifies a concrete failure of treating a predicted clean image as a verified zero-soiling measurement.

The updated interface withholds the percentage for this disagreement and offers the raw mask for inspection. It does not replace zero with the published reference or alter the model to fit the example. The other two rows show that the dense model can underestimate large translucent deposits even when screening accepts the image.

Figure extraction is useful for a limited sanity check, but does not recover original camera pixels or exact native annotations. The broadest per-case reference sensitivity interval is approximately 14.57 percentage points. The image-fraction denominator also must not be described as independently calibrated physical glass area.

# 3. Controlled coverage and a rejected model update

A background-separated rendered-support dataset uses 32 publisher-clean training photographs, eight validation photographs and eight test photographs from the corresponding original publisher partitions. Exact/close duplicate filtering is applied before rendering. Each background supplies one clean case plus four target fractions (1%, 5%, 15%, 40%), two styles (diffuse or opaque spots) and two variants: 17 cases per background.

There are 544 training, 136 validation and 136 test composites. Masks count digitally added support exactly. The photographed background is real, while the stain is rendered and the base-clean label is weak. This is not ground truth for naturally occurring dirt. Prior use of some publisher images for image-level evaluation is disclosed.

A histogram gradient-boosted pixel component was fitted on 522,097 sampled training pixels using 23 colour/texture features, existing author masks and rendered training masks. No validation/test pixel is fitted. Twenty-five blend/threshold candidates are evaluated using validation only. Activation requires at least a 20% controlled-MAE improvement, source Dice within 0.02 of the baseline, source MAE within 0.25 pp, and publisher validation balanced accuracy within 0.01.

![Figure 3. Validation tradeoff and controlled-test predictions. Lower rendered-data error alone is insufficient to activate a component that damages the source-mask guard.](coverage-figures/controlled-coverage-results.png)

| Measure | Observed outcome |
| --- | --- |
| Previous Balanced: controlled validation MAE | 25.47 pp |
| Lowest candidate controlled validation MAE | 14.77 pp, but source validation Dice fell to 0.600; candidate ineligible. |
| Selection | No candidate passed all guards; previous model retained. |
| Retained model: controlled test MAE | 29.92 pp on 136 composites. |

The stress test reveals a substantial transfer gap despite the earlier low source-domain area error. This negative result is retained. There is no claimed improvement in natural-stain percentage accuracy from this training trial.

# 4. Independent real-glass area measurements

The RR2 study [2] provides eight dark-field micrographs of naturally soiled solar glass from eight locations, plus existing expert particle-area measurements. Forty-eight selected original files were retrieved from the repository's official public ZIP, verified against published SHA-256 values, and retained without modifying their source tables. Each micrograph is 1,388 x 1,040 pixels.

The reference is the median of the ten manual-threshold operator rows actually present for each image. The CSV variable f is a fractional area: reported percent = 100 x f. Operator minimum, maximum, count and interquartile range are retained. The publication discusses eleven operators overall, but the available manual tables contain ten rows per image. Missing observations are not silently filled.

![Figure 4. Expert median and full observed operator range versus fixed automatic methods. The range is inter-operator disagreement, not a confidence interval or exact pixel ground truth.](coverage-figures/real-glass-measurements.png)

| Fixed method | N | MAE vs median (pp) | Signed bias (pp) | Inside expert range |
| --- | --- | --- | --- | --- |
| Otsu | 8 | 5.80 | -5.80 | 3/8 |
| Triangle | 8 | 6.08 | -1.27 | 5/8 |
| IsoData | 8 | 5.79 | -5.79 | 3/8 |

Otsu was declared as the primary method before these scores were computed; Triangle and IsoData are secondary comparisons. No method or fitted threshold is selected using all eight outcomes. Otsu underestimates all eight expert medians. Fine particles and differing threshold definitions make area measurement method-dependent; a simple automatic mask cannot be assumed to be independent truth.

These are real solar-glass images with published area measurements, but microscope optics and particle scale differ greatly from ordinary panel/drone photographs. This experiment validates a separate measurement comparison and its units. It does not validate the RGB U-Net, and no Dice score is claimed without corresponding independent pixel masks.

# 5. Orientation checks and disputed-zero refusal

Every new website assessment applies the complete deployed model to the same assessed region in four orientations: identity, horizontal flip, vertical flip and 180-degree rotation. Masks are mapped back before comparing locations. The primary estimate remains the identity result. The app records the percentage range, spread and overlap; it flags spread above 5 pp, changed screening decisions, substantial-mask IoU below 0.5, or dense/screening disagreement.

![Figure 5. Existing source references and orientation ranges, plus a real-photo diagnostic. A narrow transformation range is not a calibrated error bar; only 3 of 21 source references lie inside it.](coverage-figures/orientation-stability.png)

| Diagnostic cohort | Observed result |
| --- | --- |
| 21 source test cases | Two flagged; mean orientation spread 1.19 pp. Reference inside the orientation range: 3/21. This is descriptive containment, not nominal statistical coverage. |
| 32 publisher class-test photographs | 16 clean and 16 dirty, selected by fixed seeds. 25 flagged; mean spread 15.96 pp. One of the seven stable cases still has a wrong image class. No true area masks are available. |
| Disputed-zero reporting policy | If screening suppresses a raw dense mask >=0.5%, withhold the percentage and issue no cleaning-threshold decision. |

This refusal policy was added after the published-figure diagnostic exposed a false zero. It is a documented operational fix, not a newly independent validation of selective prediction. It withholds one of the seven published examples. In the 32-photo class diagnostic it would withhold 18 cases, including 14 labelled clean and four labelled dirty. This improves the honesty of the output at a cost in availability; it does not establish that remaining percentages are correct.

The API exports coverageReportable, reportableCoveragePct and reportingPolicyVersion. On disagreement, reportableCoveragePct and the threshold decision are null. The legacy coveragePct remains the forced-rule mask count for historical scoring and must not be used as a reportable measurement without the flag. Old saved disagreements are also displayed as withheld.

# 6. Reproduction, verification and next research

## Reproduce without new annotation

Install the pinned project environment and use the supplied acquisition/preparation scripts. acquire_coverage_references.py retrieves the public RR2 data; microscopy_coverage.py runs the fixed measurement comparison. acquire_published_figure.py verifies the published figure; published_figure_validation.py extracts pairs, audits overlap and scores the six frozen systems. prepare_controlled_coverage.py freezes or restores the controlled composites; train_coverage_extension.py performs the guarded training trial. audit_coverage_stability.py records the diagnostic results. Completed-run guards preserve previous outputs.

The new live API tests pass for published references, exact mask counting, automatic stability, skipping diagnostics without changing the primary estimate, saved-reference restoration and the known false-zero refusal. Seven new unit tests verify renderer area, threshold arithmetic, transformation behaviour, source units, file checksums, separated backgrounds and published-mask geometry. The earlier protocol/geometry, JavaScript, smoke and idle-connection checks are retained. Six original neural/screening artifacts were checked against the 9 December package and remain unchanged.

## Dissertation interpretation

The original source benchmark, the seven-example publication diagnostic, rendered support, real-glass microscopy and image-class tests are different evidence layers. Report their sample sizes, denominators, source dependence and reference uncertainty separately. The new area results do not establish cleaning economics, energy loss, dust mass or calibrated square metres. No guaranteed field accuracy or publication acceptance is claimed.

## Strongest next step

Obtain a larger original-camera real-panel test release with existing independent masks, preferably the authors' complete real-panel test set or another independently annotated collection. The seven published cases now form a developmental diagnostic and should not be repeatedly presented as a pristine final holdout. SegFormer and ConvNeXt are sensible candidates for that next comparison, with all model selection completed on separate validation data.

If existing public raw masks remain unavailable, a future physical known-area experiment can avoid drawing polygons: photograph removable targets with measured area and fiducial registration, then derive reference area geometrically. It still requires physical image capture and validates those targets rather than all natural dust. Pseudo-labels, Grad-CAM, box masks, orientation agreement and power-loss labels alone cannot supply independent natural-stain area truth.

# 7. Sources and evidence

[1] Go et al. Unified Generative Data Augmentation for Efficient Solar Panel Soiling Localization. Electronics 13(24), 4859 (2024), Figure 16 and Appendix A. https://doi.org/10.3390/electronics13244859 . Article CC BY 4.0; figure SHA-256 and extraction coordinates are in data/figure_reference_v1.

[2] Smestad et al. Variability and associated uncertainty in image analysis for soiling characterization in solar energy systems. Original images, methods and tables: https://doi.org/10.17632/sss2jf7t9g.1 ; associated article https://doi.org/10.1016/j.solmat.2023.112437 . Dataset CC BY 4.0.

[3] PVSDL public image-class corpus, pinned revision adb5be58b27d58f3631496df187817380b0b75de. https://huggingface.co/datasets/asdmd/PVSDL_DATASET . Individual-photo provenance remains unverified. All performance values in this addendum are computed by this project, not copied from the cited studies.
