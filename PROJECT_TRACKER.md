# Surface soiling segmentation project tracker

Updated: 9 December 2026. This file records completed work, active experiments and evidence gaps. It does not equate a plan with a completed result.

Live epoch status: [segmentation-study/STATUS.md](segmentation-study/STATUS.md).

## Research objective

Use real solar-panel images to predict stain pixels, estimate assessable coverage, classify visible soiling, and provide an explicitly defined inspection/cleaning flag. No new manual labels are required from the student. A cleaning flag is an operational rule, not a validated estimate of energy loss or cleaning economics.

## Work log

| Stage | Status | Evidence / next action |
|---|---|---|
| Initial synthetic U-Net prototype | Completed, evaluation caveats | `PROJECT_AUDIT_2026-11-04.md` |
| Public real UAV box dataset | Downloaded and audited | 137 filename representatives from 302 exports; boxes are not pixel masks |
| Real-data YOLO11n adaptation | Completed | `solar-real-data/runs/study_v1/RESULTS.md`; class-agnostic test AP50 34.47%, not pixel accuracy |
| JavaScript detector inference | Completed | `solar-real-data/detect.mjs`, ONNX/PyTorch sample comparison |
| Segmentation research workspace | Implemented and exercised | `segmentation-study/`: data acquisition, masks, frozen splits, four-model training, scoring, figures, inference and research records |
| Public pixel-mask dataset acquisition | Completed | Translucent archive downloaded: 42,840 supplied image/mask pairs, 84 source families, native 127×131. Generated/source subsets kept distinct |
| Real independent stain-mask references | Unresolved | Need suitable released real masks. No box/pseudo-mask will be presented as independent truth |
| Current model comparison | Completed six-epoch pilot | U-Net/ResNet34, SegFormer-B0, UPerNet/ConvNeXt V2-Atto, UPerNet/MobileNetV4; U-Net selected by validation Dice. Full metrics: segmentation-study/STUDY_REPORT.md |
| Mask/geometry audit and frozen grouped split | Completed for pilot | Capture-day split: 49 training families, 14 validation and 21 test source-photo candidates. 1,029 train pairs. No family/date/exact image crosses splits |
| Segmentation benchmark | Completed pilot | Selected U-Net: test Dice 0.8393, IoU 0.7433, crop coverage MAE 0.708 pp on 21 source-photo candidates. Pure warmed forward timing is separately recorded in latency.json |
| Original external classification cohort | Downloaded and scored | 25 clean + 25 dirty PVSDL publisher-labelled images, revision pinned; no pixel labels. Later treated as diagnostic because its failure informed the extension |
| Local segmentation application | Rebuilt and verified | http://127.0.0.1:4180 ; entire-image default, optional four-corner homography, draggable/numeric points, Balanced/Sensitive profiles, raw-mask disagreement, saved assessments and evidence views. No brush labels |
| Additional leakage checks | Completed with caveats | No exact decoded source-image/mask overlap across splits. 37 similar-image candidates; same physical-panel/site independence is not established. See DATA_REGISTER.md |
| Protocol and app checks | Passed after runtime repair | Nine protocol/geometry tests, eight JavaScript tests, six HTTP assessment test methods, six smoke checks and idle-connection regression. Full native-image deployment audit: both settings reproduce all 255 frozen class decisions. See final-*-tests.log / runs/deployment-verification.json |
| Held-out example loading stall | Fixed and verified, 9 December | Replaced single-request HTTP serving with threaded handling, bounded idle sockets, serialized model inference and a 60-second browser JSON deadline. Idle-connection regression, four timeout tests and all six app checks pass. Browser shows Analysis complete / 5.01% coverage |
| Random public-photo upload test | Completed, 9 December | Uniform random choice from the 50-image diagnostic cohort: general_1225_1.jpg. Local upload endpoint returned 60.1199% supplied-image coverage (992,880 / 1,651,500 pixels). No reference stain mask; watermark/footer and visible mask errors limit interpretation. Selection and result: segmentation-study/runs/random-photo-f7c49a21ba/ |
| Original external transfer diagnostic | Failed clean specificity | All models flagged all 25 clean images dirty under the fixed 0.5% rule. Preserve this failure; it is not a successful real-world validation |
| Clean-negative real-image adaptation | Completed; no accepted improvement | Three epochs using 128 public clean images as weak zero-mask negatives and 50 new image-validation labels. Baseline retained by the predefined guard/selection rule. `segmentation-study/ADAPTATION_REPORT.md` |
| Fresh image-label holdout | Scored; transfer remains inadequate | 100 fresh publisher-labelled images: balanced accuracy 50%, clean specificity 0%, dirty recall 100%. These labels cannot establish mask accuracy. Do not claim real-world cleaning readiness |
| Independent real-pixel transfer | Unresolved | Image-level clean labels cannot establish independent real-world stain-mask or area accuracy |
| Cleaning-policy demonstration | Completed on source masks | U-Net agrees with the fixed 10% crop-coverage rule on 21/21 source references. This is derived-rule agreement, not real maintenance-decision accuracy |
| Dissertation support | Technical report and portable evidence package completed | `output/pdf/SolarSight_Technical_Report.pdf` and editable report source; code/models/guides under output/submission. University-specific template/word count/declarations remain pending. Multi-seed and independent-real-pixel confirmation remain future research |

## Model selection protocol

Compare under one frozen data/label protocol. Validation Dice alone selects the initial system; coverage error and latency are descriptive secondary metrics. Do not select settings using final test results. The separate adaptation uses new image-validation balanced accuracy subject to a source-validation Dice guard, with a fresh test afterward. These compact, single-seed pilots do not establish a final statistically reliable winner. Record pretraining, capacity and convergence differences.

## Current data decisions

- Authors' UAV-soiling dataset: accepted for real-image box localisation only.
- `solar_testing-vuejk`: not accepted as stain reference masks; indexed classes appear to identify arrays.
- Translucent: audited; primarily generated, with 84 source-photo candidates, not the paper's separate 100-image real test set. Source-domain source-photo metrics are kept separate from independent-real-pixel claims.
- Third-party dust masks: not accepted without provenance and quality audit. Dataset names alone do not establish correct labels.

## Rules for reporting

No invented accuracy; no manual approval fabricated; no generated reference masks used to prove real-pixel accuracy; no whole-panel area claim for cropped/uncertain geometry. Unknown surfaces remain unknown. Keep the optional earlier annotation editor outside the default automatic experiment.


## Final extension — 9 December 2026

The accepted default is **U-Net/ResNet34 plus frozen MobileNetV4 features and a trained logistic screening head**. Source test N=21: Dice 0.8393, coverage MAE 0.708 pp. Publisher image-label test N=255: balanced accuracy 83.26%, specificity 85.82%, dirty recall 80.70% (TP 92, TN 121, FP 20, FN 22). Prior diagnostic/test use of part of the publisher split is disclosed. Previously unused N=45 (36 clean, nine dirty): balanced accuracy 86.11%.

The optional Sensitive setting increases pooled source pixel recall from 93.07% to 95.72%, while precision decreases from 95.04% to 90.91% and coverage MAE rises to 1.091 pp. Balanced remains the default. Independent real-photo stain-area accuracy remains unverified; image labels cannot establish true pixel coverage.

| Completed extension | Evidence |
|---|---|
| Four-epoch weak-positive/diffuse trial and resolution audit | Rejected by validation; runs/improvement_v2 |
| Trained colour/texture component | Rejected standalone; runs/pixel_model_v1 |
| Accepted real-image screening | runs/screening_v1/results.json; 1,186 train + 49 source train, 254 publisher validation |
| Optional recall-oriented refinement | runs/refinement_v1/results.json; Balanced remains default |
| Full-image and optional four-corner website | segmentation-study/web; homography, draggable/numeric points, masks, raw disagreement, saved assessment, evidence/help |
| Verification | Nine protocol/geometry tests, eight JavaScript tests, six HTTP assessment test methods, six smoke checks and idle-connection regression pass; native deployment audit saved separately |
| Submission support | Technical report PDF in output/pdf; editable report source in segmentation-study/submission; guides and portable package in output/submission |

Earlier table rows describe the experiments at that time. This final extension supersedes the old app/transfer status without erasing its failures. Independent real-photo pixel-area validation, repeated-seed architecture ranking, calibrated cleaning economics and general 3D work remain unresolved. University-specific dissertation formatting/requirements remain pending.

## Coverage-validation extension — 11 December 2026

| Completed | Evidence and disposition |
|---|---|
| Existing real-panel reference acquisition | Seven photo/mask pairs automatically extracted from Go et al., Figure 16; CC BY 4.0; frozen-system evaluation and prior-data overlap audit. Approximate selected-publication references, not representative field truth. |
| Controlled training and validation | 544 train / 136 validation / 136 test rendered composites, 48 distinct real-photo backgrounds. New HGB component trained but all candidates rejected by validation safeguards. Retained test MAE 29.92 pp. |
| Limited real-panel findings | Balanced forced-rule MAE 17.51 pp; raw U-Net 13.71; SegFormer 6.44; ConvNeXt V2 6.56. No winner chosen from these seven examples. |
| Independent measurement comparison | Eight real-glass micrographs and existing expert scalar references; fixed Otsu MAE 5.80 pp vs median. Separate modality, not RGB-model validation. |
| Reporting improvement | Four-orientation sensitivity card; percentage withheld on substantial dense/screen disagreement; no threshold decision on that result. Known false-zero example added. |
| Traceability | Protocol/history, all per-case results, unchanged hashes for six original artifacts, extended tests, new addendum PDF and separate dated package. Earlier 9 December ZIP preserved. |

The next research need is a larger independently referenced original-camera real-panel dataset. No new user-drawn labels were required for this extension. Published raster masks, rendered support, expert measurements, image classes and stability must not be merged into one accuracy claim. See segmentation-study/COVERAGE_VALIDATION_RUNBOOK.md and submission/COVERAGE_VALIDATION_ADDENDUM.md for reproduction and limitations.

## Real-image dataset expansion - 13 December 2026 (initial snapshot)

Existing public masks only; no new student annotation. SoilingNet: 184 original image/mask pairs acquired and checksum-verified, 121/36/27 capture-day split, five invariant tests passed, two architectures/two seeds training. De-Solar: official UAV archive downloaded (766,573,515 bytes, SHA-256 9713789620249a44ce915e2471b5089e9d91ec343a77173227332bbd1cd70be2), 3,145 type-specific paired crops audited. Class indexing and repeated-frame contamination are checked before fitting. Status and source decisions: segmentation-study/REAL_DATA_PROGRESS.json. Training and final held-out evaluation are still in progress; no new accuracy claim yet.

## Existing-mask real-image extension - 14 December 2026

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

De-Solar/SolarFormer++ author release [https://github.com/UARK-AICV/SolarFormerPlusPlus](https://github.com/UARK-AICV/SolarFormerPlusPlus), DOI10.1109/TIA.2025.3574675. Official solarPV.zip: 766,573,515 bytes, SHA-256 9713789620249a44ce915e2471b5089e9d91ec343a77173227332bbd1cd70be2. Type-specific pairs3,145; combined Multi_Model copies are not extra originals. Exact same-stem image/_Mask pairing and native geometry checked. Dirt/Droppings/Branch use1=panel,2=obstruction; Leaves/Paper use0=panel,1=obstruction;255=ignore. No new student annotation.

Retained target cohorts: 1,180 eligible training crops in482 groups;323 validation crops in160 groups;628 unchanged publisher-test crops in159 groups. Exclude1,014 training frames linked to test. Connections: exact decoded image, or same-category phash distance<=8 and normalized32x64 mask IoU>=0.85; transitive components. No included component crosses splits. Groups are approximate visual/configuration proxies, not verified independent sites/flights. Training takes one random target-group member per epoch plus121 SoilingNet-train originals and49 old source-train candidates. All1,180 frames are eligible, not necessarily all sampled in six epochs.

Two architectures (U-Net/ResNet34, SegFormer-B0) and two objectives (standard0.5 BCE+0.5 Dice; same loss plus1.0 soft area-fraction L1). Input192, batch8, seed42, six epochs, AdamW0.0001/weight decay0.0001. Two frozen-encoder epochs with encoder batchnorm in eval mode, then four full fine-tuning epochs. Fixed validation grid0.2..0.7. Selection minimizes category-macro/group-balanced coverage error with Dice>=0.60 and a raw-U-Net non-degradation guard. All selection/promotion records precede test scoring. A validation winner is not replaced by a better descriptive test result.

Global default activation checks: targetCoverageGain15Percent=True, targetDiceGuard=True, sourceDiceGuard=False, sourceAreaGuard=True, publisherClassGuard=False. The original Balanced default and optional Sensitive profile remain preserved. The optional UAV research profile is available only after target eligibility and completed held-out evaluation; it has no inherited image-level screening head. A new-domain score does not silently erase failed old-domain guards.

Separate SoilingNet original-mask study:184 originals, all368 Git blob checksums verified;121/36/27 by held-out dates; two architectures/two seeds/twelve epochs. Validation-selected segformer_b0_seed42: full-photo test area MAE 0.874 pp and Dice 0.5925; earlier complete Balanced MAE 35.322 pp on the same27 photos. Only three test dates from the shared DeepSolarEye controlled-deposition setup; not independent multi-site field evidence. Its model failed global promotion safeguards and is not deployed as the new default.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.

Actual verification and final report are under segmentation-study/submission and output/pdf. Earlier Dec9/Dec11 archives are preserved.


## Completed verification and guide review - 14 December 2026

Completed all four fixed UAV training variants and validation-locked selection, then628 native test crops in159 approximate components. SegFormer-B0 with area loss selected on validation; group/category-macro test MAE0.753pp and Dice0.8344. Matched earlier Balanced forced-rule MAE7.301pp. Area loss did not consistently improve held-out scores. The optional UAV research profile preserves failed global guards and the original default.

Scientific and regression tests pass;12 main API and12 portable-copy API tests pass. All628 native deployed pixel counts match batched evaluation exactly. Six earlier neural/screening artifacts are unchanged. New14-slide formal guide PowerPoint,10-page explanation/Q&A PDF and8-page real-image technical addendum have been rendered and visually reviewed. See segmentation-study/submission/REAL_DATA_VERIFICATION.json and REAL_DATA_PROGRESS.json. Original9/11 December archives remain preserved. No new student annotation was required.

## Research paper prepared - 17 December 2026

Created [eight-page ACM-format research paper](output/pdf/SolarSight_Research_Paper_Arkaprava_Ghosh.pdf) for the University of Birmingham course brief, with six result/data tables, two scientific figures and twelve references. Covers the source four-system comparison, audited De-Solar adaptation, standard/area-loss ablation, separate SoilingNet evidence, deployed measurement workflow, failure cases and limitations. No new accuracy claims, 3D implementation claims or invented publication metadata.

Author affiliations: IIT Madras and University of Birmingham. Primary supervisor Professor Raghunathan Rengaswamy and secondary supervisor Dr Jian Liu acknowledged; student roll omitted as not required by supplied format. Assistance declaration included. Source and supporting checks: [paper source directory](segmentation-study/paper-2026-12-17/README.md), [metric evidence audit](segmentation-study/paper-2026-12-17/evidence-audit.json), [final PDF verification](segmentation-study/paper-2026-12-17/PAPER_VERIFICATION.json).

All seven UAV rows independently recalculated from saved native pixel counts; source evidence hashes and protocol unchanged. Eight rendered final pages visually checked; all fonts embedded, no unresolved citations or horizontal overflow. No training, application changes, archive rebuilding, university upload or external submission performed. Author/supervisor review and any required additional experiments remain the academic steps specified in the course brief.

## Thorough paper review and expanded version - 17 December 2026

Created a separate [reviewed nine-page paper](output/pdf/SolarSight_Research_Paper_Arkaprava_Ghosh_Reviewed.pdf), preserving the earlier eight-page version. Seven tables, three figures and twelve references. Added full configured model sizes, the rationale for adapting U-Net/SegFormer, matched coverage plots, individual error counts and the observed 0–19.66% test-reference range. Clarified the deterministic 1,029-pair source-training subset and corrected the homography/aspect-ratio explanation. Main experimental scores and choices unchanged.

Completed 47 checks against retained scientific evidence, including 2,315 native binary masks, all 368 pinned SoilingNet source Git blobs, source/auxiliary date boundaries, validation checkpoint reconstruction, and 18 recorded model results. All nine latest PDF pages visually inspected. See [technical checks](segmentation-study/paper-2026-12-17/TECHNICAL_REVIEW.json), [review notes](segmentation-study/paper-2026-12-17/REVIEW_NOTES.md), and [final PDF verification](segmentation-study/paper-2026-12-17/PAPER_VERIFICATION.json).

Supervisor acknowledgements now use the author's first person. A separate first-person assistance declaration retains the tool name and use, following the university's published acknowledgement guidance. The pasted assessment brief specifies PDF and an appropriate venue format, without a page limit or AI-use permission. Module-specific AI permission, venue approval and the supervisor feedback meeting are not independently verified. No new training, application changes, external submission or supervisor contact performed.

### Requested declaration removal

Removed only the separate assistance-declaration section at the user's explicit request, for discussion separately with the guide. The reviewed paper remains nine pages. Source comparison confirms every other manuscript character is unchanged; rendered pages 1–8 are pixel-identical. Page 9 was visually checked after reference reflow. The first-person supervisor acknowledgements and all scientific content remain unchanged. See `segmentation-study/paper-2026-12-17/DECLARATION_REMOVAL_VERIFICATION.json`. No new training or application changes.

## Generic-template master's report completed - 17 December 2026

Created [master's project report PDF](output/pdf/SolarSight_Masters_Project_Report.pdf) from the user's `Generic Report Template.zip`, within the supplied 40-page limit. Exactly 40 physical pages including cover, front matter, bibliography and appendices: ten main chapters, two appendices, four figures, ten tables, one inference algorithm and twelve references. Preserved the A4/10 pt/one-sided report structure, original Birmingham crest, Sonny chapter styling, Roman/Arabic numbering and `abbrv` bibliography. Supplied primary/secondary supervisor details and first-person acknowledgements included; generic example author, old year and sample sponsorship excluded.

Expanded the verified paper with data-role explanations, inference/validation workflow, software verification, an explicitly illustrative worked metric example and proposed general-3D surface measurement. Numerical tables/macros and source evidence hashes match the paper; no new experiments or unrestricted accuracy claims invented. Vector plot labels were resized for report readability and the five-category montage split into two larger panels. All 40 pages visually inspected; final repaired pages re-inspected. Citation, font embedding, bounds, page-limit and archive integrity checks passed.

Editable source: [LaTeX ZIP](output/reports/SolarSight_Masters_Report_LaTeX_Source.zip). Provenance, source builders and checks: [report records](segmentation-study/report-2026-12-17/README.md). The separate nine-page paper's hash is unchanged. No new training, inference, application changes, supervisor contact or external submission. Assistance declaration remains excluded at the user's request for separate discussion with the guide.

## Joint-programme report cover and front-matter review - 17 December 2026

Updated [final 40-page report](output/pdf/SolarSight_Masters_Project_Report_Final.pdf) and [editable sources](output/reports/SolarSight_Masters_Report_LaTeX_Source_Final.zip). The cover uses the peer report's original institutional logos at matching measured positions and sizes, Joint MSc in Data Science, IITM roll DA25C003 and UoB ID 3103993. Both supervisors appear on the cover; no partial-fulfilment wording is used.

Expanded first-person thanks to the primary guide, WCTE colleagues, secondary guide, mother and IIT Madras friends Viraj, Abhishek, Kashif, Puneet, Shivam, Venkata Prakash and Devashish. Official positions were checked against IITM/WCTE/Birmingham sources; personal contributions follow the user's account. The latest requested brief Generative AI Assistance Statement identifies GPT and its uses accurately.

Reduced the template's large front-matter heading gaps consistently, retaining its margins, typography and Sonny rules. Reviewed all updated front-matter renders; contents, page numbering and 40-page total remain correct. All ten scientific chapter sources, numerical tables and frozen evidence are unchanged. Font embedding, page bounds, resolved references, logo geometry and source archive checks passed. See FRONT_MATTER_REVIEW.json and REPORT_VERIFICATION.json in the report records. The separate nine-page paper remains unchanged. No training, application changes or external submission.

### Final submission review

Removed "automated checks" from the generative AI statement, rewrote the primary-guide acknowledgement with a single Professor title, and removed em dashes throughout the PDF. Added paragraph widow/orphan protection to avoid a result value stranded after a page break. The report remains 40 pages. Both embedded institutional logos were compared pixel for pixel with the reference assets, and all student/guide details were checked. Scientific chapter source hashes and numerical tables are unchanged. Reran all 47 scientific audit checks successfully, including 2,315 native references and 18 recorded model results. Re-inspected changed physical pages 1, 3 and 21-24; the other 34 renders are identical to previously reviewed pages. Detailed record: segmentation-study/report-2026-12-17/FINAL_SUBMISSION_REVIEW.json. No new training or external submission.

## GitHub reproducibility and Honour Code - 18 December 2026

At the user's request, replaced the short assistance statement with a concise Honour Code, acknowledging the student's project direction and GPT's implementation, scripting and report assistance. Replaced Appendix B with practical reproducibility information, the project GitHub URL, contents, setup/start commands and retained evidence. The user reports the primary supervisor accepts GitHub instead of GitLab. The report remains 40 pages; only physical pages 3, 5, 6, 8, 39 and 40 changed. The other 34 renders, all scientific chapter sources and numerical results are unchanged.

Prepared an additive public repository update covering code, experiment protocols, manifests, all retained trained artifacts, histories, per-image results, reports, editable sources and presentations. Original datasets, personal uploads/resumes, environments, dependency caches and duplicate delivery directories are excluded. Weights are stored in checked binary parts and restored exactly during setup. Original prototype code/history are preserved and its earlier promotional README archived. A staged-copy test passed nine geometry/protocol tests and six application/artifact checks, including exact native UAV pixel parity and both deployed model profiles. All 17 reconstructed artifacts match original SHA-256 values. No new training or accuracy study was performed. The completed snapshot was published on 18 December 2026 at https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision/commit/efd8dec4e2d9c046b0268e8d4afaf00583b46a4c. Publication verification is retained in segmentation-study/submission/PUBLIC_GITHUB_PUBLICATION_VERIFICATION.json.

### Local website address removed from the report

Removed only the sentence containing the local application address from Appendix B, at the user's request. The GitHub repository link and run instructions remain. The rebuilt report is 40 pages; only physical pages 39 and 40 reflowed, while the other 38 rendered pages are pixel-identical. Source comparison confirms the single-sentence deletion. PDF text and link annotations contain no localhost address. The final PDF and editable sources were updated together. See segmentation-study/report-2026-12-17/LOCAL_LINK_REMOVAL_VERIFICATION.json.

### Honour Code wording revision

Shortened the GPT-assistance sentence at the user's request, retaining the code, debugging and data/evaluation-script wording. The report remains 40 pages. Only physical page 3 changed; the other 39 pages are pixel-identical. All scientific chapter sources, results and the separate research paper are unchanged. Updated both the canonical report and its named dissertation copy, alongside the editable source package. See segmentation-study/report-2026-12-17/HONOUR_PHRASE_REMOVAL_VERIFICATION.json.

### Submission filename and paper code-availability statement

Named the dissertation Ghosh-axg1200.pdf at the user's request, preserving its exact 40-page contents. Added Code Availability after the research paper's references with the public GitHub URL, and removed the earlier conflicting no-public-deposit clause. The paper remains nine pages, with pages 1-8 pixel-identical and all scientific text, numerical results and reference entries unchanged. Updated the named research-paper copy. The report generator now uses an exact frozen snapshot of its approved paper source so subsequent paper-only wording edits cannot change the dissertation. See segmentation-study/paper-2026-12-17/GITHUB_AVAILABILITY_VERIFICATION.json.
