"""Build a dissertation-support technical report from frozen measured results.

Run with a Python containing reportlab and pypdf. Figures are made separately
by submission_figures.py in the training environment. No model is retuned here.
"""
import json,re,html
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Image,KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent/'output/pdf';OUT.mkdir(parents=True,exist_ok=True)
SUB=ROOT/'submission';SUB.mkdir(exist_ok=True)
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def pct(v):return f'{100*v:.2f}%'
comparison=read('runs/pilot_v2/comparison.json');screen=read('runs/screening_v1/results.json');refine=read('runs/refinement_v1/results.json')
pixel=screen['results']['selected']['pairedSourcePixelTest'];cls=screen['results']['selected']['publisherImageTest'];unused=screen['results']['selected']['previouslyUnusedImageSubset'];sensitive=refine['results']['selected']['pairedSourcePixelTest']
names={'unet_resnet34':'U-Net / ResNet34','segformer_b0':'SegFormer-B0','upernet_convnextv2_atto':'UPerNet / ConvNeXt V2-Atto','upernet_mobilenetv4':'UPerNet / MobileNetV4'}
pages=[]
def page(title,*blocks):pages.append((title,blocks))
def p(text):return ('p',text)
def sub(text):return ('sub',text)
def table(headers,rows,widths=None):return ('table',(headers,rows,widths))
def fig(name,caption,height=170):return ('fig',(name,caption,height))
def code(text):return ('code',text)

page('Computer Vision for Solar-Panel Soiling Coverage Assessment',
 p('Arkaprava Ghosh<br/>Walmart Center for Tech Excellence (WCTE)<br/>Master\'s project | Technical report and dissertation-support draft<br/>9 December 2026'),
 sub('Abstract'),
 p('This project develops a reproducible computer-vision system for identifying visible solar-panel soiling and estimating its coverage. Four pretrained segmentation systems are compared using existing author-supplied masks, with source-family and capture-date separation. A browser application accepts a photograph, measures the entire image by default, or rectifies a user-selected four-corner panel region before calculating coverage. No new manual training annotations are created.'),
 p(f'Validation selects U-Net/ResNet34. On 21 source-photo candidates within a primarily generated public release, it obtains mean foreground Dice {pixel["meanDice"]:.4f} and coverage mean absolute error {pixel["cropCoverageMAE_PP"]:.3f} percentage points. Initial transfer to a public clean/dirty image collection exposes severe clean-image false positives. A frozen MobileNetV4 feature extractor and trained logistic screening head improve complete-system balanced classification accuracy from 50.00% to {pct(cls["balancedAccuracy"])} on the publisher\'s 255-image test split while preserving source-pixel scores. Prior diagnostic use of part of that split is disclosed; the previously unused 45-image subset scores {pct(unused["balancedAccuracy"])} and contains only nine dirty examples.'),
 p('An optional recall-oriented refinement increases pooled source pixel recall from 93.07% to 95.72%, with lower precision and higher coverage error. Software tests verify mask counting, geometric correction, model deployment and application behaviour. Independent stain-mask accuracy on unrelated real photographs remains unverified: clean/dirty labels cannot validate true stained area. The contribution is a tested research prototype and transparent transfer study, rather than a claim of universal or economically validated cleaning accuracy.'),
 p('<b>Keywords:</b> semantic segmentation; solar-panel soiling; coverage estimation; domain shift; image screening; planar homography.'),
)
page('1. Problem, scope and earlier work',
 sub('Research questions'),
 p('RQ1: Under a frozen source-domain protocol, how do a U-Net baseline and three contemporary segmentation systems compare in boundary overlap and coverage error?<br/>RQ2: Can public clean/dirty image labels reduce false-positive soiling predictions without inventing positive pixel masks?<br/>RQ3: Can an inspectable application calculate image coverage and perspective-corrected planar-region coverage consistently with its output mask?'),
 p('The desired output is a binary visible-soiling mask and a percentage. The positive class pools cleaning-relevant visible material such as dust and bird droppings where the available labels support that interpretation. It does not identify each material independently. Reflections, stains in coatings and shadows are not guaranteed to be distinguished. No separate validated dust-versus-dropping classifier is claimed.'),
 sub('How the project evolved'),
 table(['Stage','Completed contribution','Limit'],[
 ['Initial prototype','Synthetic-data U-Net and interactive coverage concept','Synthetic performance is not real-image validation.'],
 ['Real UAV extension','YOLO11n detector; public dust/bird-dropping boxes; JavaScript ONNX inference','Test AP50 34.47% is detection performance; boxes cannot establish pixel coverage.'],
 ['Current study','Four-system pixel benchmark, real-image screening, optional refinement and rectified-region application','Real stain-area transfer still lacks independent pixel truth.'],
 ],[92,203,173]),
 p('Earlier prototype and detector files are preserved. The current segmentation workspace is separate, so its metrics are not substituted for the older detector. PatchCore anomaly detection was an early conceptual direction, not the trained segmentation model reported here. An anomaly score alone would not establish a calibrated soiling-area mask.'),
 sub('Meaning of cleaning support'),
 p('An operator can choose a review threshold, initially 10% visible coverage. The app flags an image for inspection when the predicted fraction crosses that threshold. This demonstrates a transparent rule; it does not estimate energy loss, dust mass, transmittance or the cost-benefit of cleaning. Those require additional physical and operational measurements.'),
)
page('2. Public data and label provenance',
 table(['Data source','Available supervision','Use in this project'],[
 ['Translucent author release [1]','42,840 image/mask pairs derived from 84 source families; native 127 x 131 pixels','1,029 train pairs from 49 families; 14 validation and 21 test source-photo candidates.'],
 ['PVSDL public release [2]','1,700 clean/dirty image labels; no stain masks','Screening split after duplicate filtering: 1,186 train, 254 validation, 255 test.'],
 ['UAV soiling dataset [3]','Dust and bird-dropping boxes','Earlier detection experiment, retained separately. Not used as stain-mask ground truth.'],
 ],[114,177,177]),
 p('Translucent is primarily generated. Each source family has many correlated variants; 42,840 pairs must not be described as 42,840 independent camera observations. The 84 unprefixed source-photo candidates are identified by filenames and appearance, without independent original-camera verification. They are not the separate 100-image real test set described in the source paper. That external set was not located and verified in the downloaded archive.'),
 p('The supplied JPEG masks are thresholded at 128 and stored as binary PNGs. Training selects a deterministic subset of generated examples; validation and test use only source-photo candidates. Capture dates and source families do not cross splits. An additional audit finds no exact decoded image or exact binary-mask overlap across splits. Perceptual similarity flags 37 candidate pairs with shared panel-like backgrounds. Physical-panel and site independence is not established.'),
 p('PVSDL filename suffixes encode clean (0) or dirty (1), following the publisher card. The study uses revision adb5be58b27d58f3631496df187817380b0b75de. Its varied photographs include close-ups, background scenes, watermarks and stock imagery. Automatic exact/very-close duplicate filtering excludes four training and one validation entry, retaining the publisher test set first. This is a bounded duplicate check, not proof of unseen-site independence.'),
 sub('No new manual annotation'),
 p('Existing source masks supervise positive pixels. Publisher clean labels can supply weak zero-mask training targets, conditional on label correctness. Dirty image labels supervise image presence only; they are never converted to all-positive stain masks. Simulated diffuse-dust supports are used solely as training augmentation. Neither pseudo-labels nor simulated labels are used as independent real-pixel test truth.'),
 p('Source manifests, original checksums and acquisition scripts are retained. The PVSDL card declares MIT, but individual-image provenance was not independently established. The article licence does not automatically establish the rights of its separate archive. Dataset and model attribution remain separate from project code; no blanket relicensing is asserted.'),
)
page('3. Segmentation protocol and metrics',
 p('Four systems use ImageNet-based public pretraining: U-Net/ResNet34 [4], SegFormer-B0 [5], UPerNet/ConvNeXt V2-Atto [6,7], and UPerNet/MobileNetV4-ConvSmall [7,8]. Their different backbones, capacities and pretraining are recorded. This is a comparison of complete systems, not a controlled decoder-only ablation or a claim to evaluate the newest 2026 architecture.'),
 table(['Setting','Frozen first-pilot choice'],[
 ['Input / training','128 x 128 RGB; seed 42; six epochs per system; batch size 8.'],
 ['Optimization','AdamW; learning rate 0.0003; weight decay 0.0001.'],
 ['Loss / augmentation','0.5 binary cross-entropy + 0.5 soft Dice; paired flips and brightness changes.'],
 ['Checkpoint','Highest validation Dice at pixel threshold 0.5.'],
 ['Final pixel threshold','Validation search from 0.1 to 0.9; selected U-Net threshold 0.4.'],
 ['Architecture choice','Highest resulting validation Dice; test ranking does not change selection.'],
 ],[112,356]),
 p('The three core systems and predeclared MobileNetV4 candidate run in separate execution groups with matched nominal settings. Each run fixes its checkpoints and threshold before scoring its test set. The final merge applies the predeclared validation-only selection rule. Training loader sequences are deterministic but not identically reset between every architecture in the initial run. Equal epoch counts do not guarantee equal convergence; repeated seeds and stronger tuning remain future work.'),
 sub('Pixel and area measures'),
 p('For true-positive, false-positive and false-negative stain pixels:<br/><b>Dice = 2TP / (2TP + FP + FN)</b><br/><b>IoU = TP / (TP + FP + FN)</b><br/><b>Coverage (%) = 100 x stain pixels / assessed pixels</b><br/><b>Coverage MAE (pp) = mean absolute difference between predicted and reference percentages.</b>'),
 p('Dice and IoU are averaged per image. Pixel precision and recall pool counts across the evaluated pixels. An empty prediction and empty reference receive Dice and IoU of 1; zero-denominator pooled precision/recall use 0. Source clean specificity is undefined because the source cohort contains no verified clean negative photographs. Predictions are resized back to native geometry before pixel scoring. Raw pixel accuracy is not the principal metric because background dominance can conceal missed small stains.'),
 p('For public image labels, the complete system predicts dirty when at least 0.5% of assessed pixels are predicted stained. Balanced accuracy is the mean of dirty recall and clean specificity. This presence rule is distinct from the adjustable 10% cleaning-review demonstration.'),
)
page('4. Four-system source-domain results',
 table(['System','Val Dice','Test Dice','Test IoU','MAE (pp)'],[
 [names[r['model']],f'{r["validationDice"]:.4f}',f'{r["test"]["meanDice"]:.4f}',f'{r["test"]["meanIoU"]:.4f}',f'{r["test"]["cropCoverageMAE_PP"]:.3f}']for r in comparison['results']
 ],[204,62,65,65,72]),
 fig('model-comparison.png','Figure 1. Six-epoch, single-seed benchmark. Test scores are descriptive; validation selects U-Net.',172),
 p('U-Net/ResNet34 is selected by validation Dice (0.7347). Its held-out source score is Dice 0.8393 and coverage MAE 0.708 pp. ConvNeXt V2 has the highest descriptive test Dice (0.8498), but that observation does not retroactively select it. The small, correlated source cohort cannot establish a statistically reliable final architecture ranking.'),
 fig('benchmark-example.png','Figure 2. Median author-reference coverage among the 21 source test cases, chosen by a fixed rule. Source: Translucent author release [1]; prediction from this study. Native image is only 127 x 131 pixels.',133),
 p('The app example produces 5.0129% coverage against 5.6260% author reference, an absolute error of 0.6131 pp. This illustrates agreement on one source-domain example, not true accuracy on an arbitrary uploaded photo. Identical percentages can hide different boundaries; the test suite includes an independent 2 x 2 counterexample with zero area error but Dice 0.5.'),
)
page('5. Transfer failures and rejected improvements',
 p('The original public-photo diagnostic uses 25 clean and 25 dirty PVSDL test images. Every segmentation system labels every image dirty under the fixed 0.5% frame-area rule: balanced accuracy 50%, specificity 0%, dirty recall 100%. This failure is retained in the record. It reveals that source-domain mask quality alone is insufficient for diverse photographs.'),
 table(['Experiment','Training / validation design','Outcome'],[
 ['Clean-negative adaptation','128 public clean training photos; 50 new validation labels; three epochs, source-mask quality guard','No accepted adapted checkpoint. Baseline retained. Fresh 100-image class test: 50% balanced accuracy.'],
 ['Diffuse-dust / weak-positive extension','Author masks, procedural dust, real clean negatives, 128 real dirty images with top-1% multiple-instance loss; four epochs','No candidate passed validation activation guards. 256-pixel CNN inference also degraded source-mask quality.'],
 ['Colour / texture pixel model','23 RGB, HSV, Lab, local-statistic and gradient features; histogram gradient boosting; sampled source pixels, weak clean negatives and simulated dust','Rejected as a standalone coverage profile. Clean false positives remained. Its trained component is later used only in a separately guarded optional refinement.'],
 ],[111,195,162]),
 p('The extension mixed batches contain author-mask positives, rendered diffuse dust, real clean negatives and weak dirty examples. Encoder and BatchNorm statistics are frozen during the weak-positive trial. Synthetic dust support has a stated opacity threshold and is not a measurement of dust mass. Dirty image supervision asks for some positive evidence, rather than pretending the image label identifies every positive pixel.'),
 p('Each experiment records its candidate settings and activation rule before evaluating its new or paired test scores. Rejected models do not silently replace a successful source checkpoint. A larger input, a lower pixel threshold or adding public images is not assumed to improve generalization; the results must justify deployment.'),
 sub('History of test observation'),
 p('The diagnostic and subsequent fresh class cohorts influenced later research questions. The final publisher test split therefore contains previously observed cases. This is disclosed rather than relabelled as a pristine final holdout. The final screening study reports the complete publisher test and a separately identified previously unused subset; neither is claimed to be a new physical-site benchmark.'),
)
page('6. Classification-assisted segmentation',
 p('The accepted extension keeps the validation-selected U-Net dense predictor and learns an image-level screening stage. A public pretrained MobileNetV4-ConvSmall encoder is frozen and run in evaluation mode at 224 x 224. A StandardScaler and class-balanced logistic-regression head are fitted only on the 1,186 included publisher training images plus 49 source-training photographs. Cached embeddings do not fit the scaler or head on validation or test images.'),
 p('Candidate regularization C is 0.1, 1 or 10; screening cutoffs are 0.1, 0.25, 0.5 or 0.75; pixel cutoffs are 0.3, 0.4 or 0.5. Validation maximizes complete-system balanced accuracy while keeping source-validation Dice within 0.03 and coverage MAE within 0.5 pp of baseline. Activation requires at least a 0.05 balanced-accuracy gain. Selected settings are C = 0.1, screening cutoff = 0.5 and pixel cutoff = 0.4.'),
 fig('screening-confusion.png','Figure 3. Complete-system image-class confusion matrices on the same 255 publisher test images. Positive = dirty. This evaluates label agreement, not stain area.',174),
 table(['Measure','Original','Selected'],[
 ['Balanced accuracy','50.00%',pct(cls['balancedAccuracy'])],['Clean specificity','0.00%',pct(cls['specificity'])],['Dirty recall','100.00%',pct(cls['recall'])],['Source test mean Dice','0.8393',f'{pixel["meanDice"]:.4f}'],['Source coverage MAE','0.708 pp',f'{pixel["cropCoverageMAE_PP"]:.3f} pp'],
 ],[220,124,124]),
 p('The selected system has TP = 92, TN = 121, FP = 20 and FN = 22; ordinary accuracy is 83.53%. The previously unused 45-image subset has 36 clean and nine dirty images: TP = 8, TN = 30, FP = 6, FN = 1; balanced accuracy 86.11%. Its small positive count makes this evidence limited. Suppression is a model prediction, not proof of clean glass. The app retains the raw mask and displays a disagreement notice when screening overrides substantial dense predictions.'),
)
page('7. Optional sensitivity setting',
 p('To address missed stain pixels, a separate validation-only refinement keeps the accepted screening head fixed. It blends the original dense probability with the previously trained colour/texture model. Candidate blend weights are 0, 0.25, 0.5, 0.75 or 1; candidate pixel cutoffs are 0.25 through 0.8 at the declared grid points. Selection maximizes pooled foreground recall under source Dice, coverage-error and publisher-validation balanced-accuracy guards. The diagnostic random stock photo does not determine these settings.'),
 p('The accepted sensitive setting is 0.75 x U-Net probability + 0.25 x colour/texture probability, thresholded at 0.25. The colour model operates at maximum side 512 without upscaling; probabilities are mapped to native assessed coordinates before counting. This is a calibrated operating tradeoff on the available validation set, not free recovery of all missed dust.'),
 table(['21 source test cases','Balanced default','Sensitive optional'],[
 ['Pooled pixel recall',pct(pixel['pixelRecall']),pct(sensitive['pixelRecall'])],['Pooled pixel precision',pct(pixel['pixelPrecision']),pct(sensitive['pixelPrecision'])],['Mean foreground Dice',f'{pixel["meanDice"]:.4f}',f'{sensitive["meanDice"]:.4f}'],['Coverage MAE (pp)',f'{pixel["cropCoverageMAE_PP"]:.3f}',f'{sensitive["cropCoverageMAE_PP"]:.3f}'],['Publisher class balanced accuracy',pct(cls['balancedAccuracy']),pct(refine['results']['selected']['publisherImageTest']['balancedAccuracy'])],
 ],[220,124,124]),
 fig('sensitivity-tradeoff.png','Figure 4. Paired source test tradeoff. Recall improves by 2.65 percentage points, but precision falls by 4.14 points and coverage MAE increases by 0.383 pp.',176),
 p('Balanced remains the default because estimating coverage is the main task. Sensitive is available under Detection options for an operator who wishes to inspect a more inclusive mask. Both profiles retain the same real-image screening mechanism and expose their parameters and file hashes in the assessment JSON. The observed source-pixel recall improvement does not establish that diffuse dust on an unfamiliar real photograph is correctly measured.'),
)
page('8. Assessment geometry and coverage',
 p('In entire-image mode, the denominator contains every uploaded image pixel. Roofs, sky, logos and unselected panels are therefore part of that percentage. This is an image fraction; a panel-area interpretation requires an appropriate panel crop or the optional four-corner mode. The application never silently claims to have established the whole panel boundary.'),
 p('Four-corner mode validates four finite, distinct, in-bounds points forming a convex quadrilateral. Click order is normalized around the centroid. A homography maps the selected quadrilateral to a rectangle using OpenCV getPerspectiveTransform and warpPerspective [9]. Output dimensions use mean opposite-edge lengths, capped at a 2,048-pixel maximum side. Images use linear interpolation; an existing reference mask uses nearest-neighbour interpolation.'),
 code('[u, v, 1]^T ~ H [x, y, 1]^T\nCoverage = 100 x sum(binary stain mask) / (rectified width x height)'),
 fig('homography-oracle.png','Figure 5. Independent geometry-only oracle: a surface with exactly 25% red area is projected and rectified. Recovery is tested within 1.2 percentage points. This verifies geometry, not learned stain segmentation.',150),
 p('For one flat rectangular surface under a pinhole-camera approximation with negligible lens distortion, this mapping removes projective area distortion. The unknown physical aspect ratio introduces a constant stretch of the rectified axes, which cancels in the area ratio. It does not supply absolute square metres. The selected corners must represent the intended physical rectangle; a wrong quadrilateral can produce a mathematically valid but physically misleading fraction.'),
 p('Masks can be inverse-projected onto the original image for inspection, but the percentage is counted on the rectified assessment surface. Background outside the selected polygon is excluded. A geometry record stores normalized corners, pixel corners, homography, inverse transform, assessed size and assumptions. The benchmark reference, when available, undergoes the same transform.'),
 sub('Limits of a single photograph'),
 p('This procedure does not reconstruct hidden or occluded glass, correct arbitrary lens distortion, or measure curved/general 3D surfaces. A later 3D extension would require calibrated multiview geometry or RGB-D, a textured mesh, visibility handling and area-weighted label fusion. Two-dimensional pixel counting must not be presented as that extension.'),
)
page('9. Working application and deployment',
 p('SolarSight is a local browser application with a JavaScript interface and a Python/PyTorch inference service. It runs without Anaconda, a paid API, cloud inference or manual training annotation. The visual design uses a restrained green-and-cream palette, clear numbered steps, direct example buttons, a large image workspace and separate evidence/help views.'),
 table(['User action','System response'],[
 ['Choose image / drag and drop','Validate size; preview photograph; support EXIF-oriented phone images.'],
 ['Entire image (default)','Assess all uploaded pixels and state the denominator clearly.'],
 ['Select four panel corners','Click in any order; drag or edit numeric coordinates; undo/reset; reject invalid shapes.'],
 ['Analyse','Run selected dense and screening models; calculate native mask coverage; show review policy.'],
 ['Inspect','Switch overlay, binary mask, raw pre-screen mask, assessed image and projection onto the original. Adjust image/overlay comparison slider.'],
 ['Save / reopen','Download overlay and complete assessment JSON; reopen local saved-result URL; use browser print view.'],
 ],[133,335]),
 p('The default setting is Balanced and the default area is Entire image. Four corners are a voluntary assessment interaction, not a request to annotate a training dataset. Option changes invalidate old results; request-version checks prevent a stale response from appearing after the image or area changes. The real-dust demo is a previously inspected diagnostic photograph with a watermark/footer and no reference stain mask. Its apparent coverage must not be quoted as measured ground truth.'),
 sub('Service behaviour'),
 p('The server binds to 127.0.0.1. A threaded HTTP server and bounded socket reads prevent an idle browser connection blocking predictions. A lock serializes model inference; simultaneous predictions receive a busy response. The browser applies a 60-second deadline covering headers and JSON body, and restores controls after errors. Uploads are limited to 8 MB and 20 megapixels. Nearly textureless images abstain. These checks improve reliability but do not constitute a complete out-of-distribution detector.'),
 p('Results remain on the local computer under runs/app. Each assessment includes integer counts, exact unrounded percentage, model/profile hashes, screening decision, review threshold and geometry assumptions. The service is a single-machine research demo, not an authenticated or Internet-hardened production service.'),
)
page('10. Verification and evidence',
 table(['Check group','Observed result'],[
 ['Protocol unit tests (6)','Pass: split/date rules, empty-image abstention, unrounded review threshold and independent metric oracle.'],
 ['Geometry tests (3)','Pass: known 25% area recovered after perspective transform, click-order invariance and invalid-boundary rejection.'],
 ['JavaScript request tests (4)','Pass: stalled headers/body timeout, successful completion and distinguishable network errors.'],
 ['JavaScript coordinate tests (4)','Pass: offset/scaled pointer mapping, drag clamping, unordered convex corners and invalid hulls.'],
 ['Deployed assessment API tests (6)','Pass: whole image, rectification, reference transform, saved rerun, invalid input, real JPEG upload/EXIF, both profile parity and screening disagreement/raw-mask retention.'],
 ['App integration checks (6)','Pass: metrics, example/reference, exact mask count, benchmark parity, blank-image abstention and cross-origin rejection.'],
 ['Idle-connection regression','Pass: a deliberately idle TCP connection does not block health or actual prediction.'],
 ],[144,324]),
 p('The final six API test methods contain multiple assertions and subcases; they are not six independent model-accuracy experiments. Exact output-mask counting is checked against the reported integer counts and percentage. Both deployed settings reproduce the frozen source example coverage to seven decimal places and have distinct profile fingerprints. A public clean verification image confirms that screening can return zero while retaining its nonzero raw dense mask and disagreement signal.'),
 p('Browser interaction verifies example loading, whole-image prediction, four-corner mode, editable coordinates, rectified analysis, binary-mask tabs, saved-result restoration and evidence navigation. Desktop and narrow layouts are inspected. The earlier endless analysis state is addressed by the HTTP and browser deadline changes. Image uploads are exercised with JPEG bytes and EXIF orientation through the actual endpoint; built-in examples exercise the complete browser-to-server prediction flow.'),
 p('A post-selection deployment audit also applies the actual native-image prediction function to all 255 publisher test photographs for both settings, suppressing PNG file writes only. Both profiles reproduce all 255 frozen working-grid class decisions, with zero differences. Per-case native-image outputs are saved in runs/deployment-verification.json. This audit does not tune any setting or create a fresh cohort.'),
 p('A compact submission copy is launched separately and tested on an alternate local port before packaging. Logs, frozen result JSON, manifests and model weights allow a reviewer to distinguish functional correctness from measured predictive performance. Full instructions are in USER_GUIDE.md and RUNBOOK.md.'),
)
page('11. Discussion, limitations and next research',
 sub('What the evidence supports'),
 p('The study demonstrates a repeatable source-mask comparison, identifies a substantial transfer failure, and tests a classification-assisted remedy without inventing dirty pixel labels. It implements auditable coverage arithmetic and a geometrically defensible optional planar-region workflow. Rejected experiments and the sensitive-setting tradeoff are retained, so the final system is explained through measured decisions.'),
 sub('What remains unverified'),
 p('The principal unresolved issue is real-photo stain-area accuracy. Image-level labels answer whether the predicted class agrees with the publisher; they cannot establish where every stain pixel lies. A correct clean/dirty decision can coexist with a very wrong percentage. Screening can suppress false positives but also misses dirty images: 22 false negatives remain among 114 dirty publisher test photographs. Small source stains, reflections, homogeneous dust, unfamiliar cameras and backgrounds remain challenging.'),
 p('There are only 84 source families, native resolution is low, source-camera provenance is not independently confirmed and physical-site separation is unknown. Augmentations increase training variation, not independent sample size. Six epochs and one seed do not establish model convergence or a stable architecture ranking. Multiple developmental uses of related publisher test cohorts limit confirmatory claims; the unused subset is small and class-imbalanced. No calibrated uncertainty interval or dedicated out-of-distribution detector is deployed.'),
 p('Planar homography assumes correct corners, a flat rectangle and negligible lens distortion. It cannot validate the selected physical glass area or recover occlusion. Visible area is not opacity, mass or energy loss. The illustrative review flag has not been optimized against cleaning costs, irradiance or electrical output.'),
 sub('Recommended next study'),
 p('Freeze a genuinely new site/camera/time holdout with existing independently verified pixel masks if suitable data becomes available. If new expert annotation is later authorized, publish the protocol, inter-rater agreement and ambiguous-pixel rules before testing. Repeat training with multiple seeds and matched loader resets, investigate higher-resolution training with sufficient native detail, and report paired uncertainty at the actual independent site/family level. Add a panel/glass detector with separately validated boundaries. Couple coverage to before/after cleaning and electrical measurements before making maintenance-effectiveness claims.'),
 p('For a future 3D portal, calibrated multiview or depth input should produce a mesh with known visibility. Fuse per-view stain probabilities onto surface triangles and calculate stained triangle area divided by observed surface area, accounting for occlusion and uncertainty. Validate on objects with known stain-area references. That work is planned, not implemented in this solar submission.'),
)
page('12. Reproduction and submission guide',
 sub('Run the included model'),
 code('cd segmentation-study\n.\\setup-solarsight.ps1   # another Windows computer, once\n.\\start-solarsight.ps1\n# Open http://127.0.0.1:4180'),
 p('On the current workspace the existing plain Python environment is reused; no retraining is needed. On another computer, Python 3.12 and Internet access are required for initial package installation. The trained U-Net, other benchmark checkpoints, screening encoder/head and optional pixel head are supplied. Application requirements are pinned in requirements-app.txt; the complete training environment is recorded in requirements.lock.txt.'),
 sub('Reproduce the research'),
 p('Work on a separate extracted copy to preserve the submitted evidence. Install the full lock file using the official PyTorch CPU package index. restore_frozen_data.py verifies/restores the original public files at their frozen paths without changing labels or splits. The compact package omits most source photographs; manifests remain available. Follow RUNBOOK.md for acquisition, four-model benchmarking, discarded adaptations, screening and refinement. Existing completed run guards avoid silent relabelling of old weights. A fresh training experiment needs separate output directories or an archival copy of the submitted runs.'),
 table(['Artifact','Purpose'],[
 ['submission/TECHNICAL_REPORT.md','Editable source of this report. University-specific formatting and required declarations remain to be added by the student.'],
 ['USER_GUIDE.md / RUNBOOK.md','Demonstration, installation, inference and research reproduction.'],
 ['runs/pilot_v2/','Four-system results, checkpoints, thresholds, per-image metrics and figures.'],
 ['runs/screening_v1/ and refinement_v1/','Accepted settings, validation candidates, class/pixel results and trained heads.'],
 ['data/*/manifest.json','Frozen source identities, labels, dates/splits, checksums and prior test-use history.'],
 ['PROJECT_TRACKER.md / EXPERIMENT_LOG.md','Project evolution, completed work, failures and unresolved evidence.'],
 ['PACKAGE_MANIFEST.json','Checksums of the portable package files.'],
 ],[212,256]),
 p('This working software and evidence package supports a dissertation; publication is not guaranteed. University-specific formatting, word count, ethics and authorship/AI-disclosure requirements remain unconfirmed. The student should verify the work, understand its assumptions and adapt the report to course rules before submission.'),
)
page('13. References and frozen identifiers',
 p('[1] Translucent author dataset and associated article. Electronics 13(24), 4859 (2024). DOI: 10.3390/electronics13244859. Author release: https://translucentdata.github.io/Tanslucentdata.github.io/ .'),
 p('[2] asdmd. PVSDL_DATASET, public Hugging Face dataset. https://huggingface.co/datasets/asdmd/PVSDL_DATASET . Frozen revision is recorded below. Image labels only.'),
 p('[3] IA-Cobotics. AI-driven solar-panel inspection dataset / associated Sensors article (2025), DOI: 10.3390/s25030738. https://www.ia-cobotics.com/research-projects/ai-driven-sola-panel-inspection . Earlier box-detection work only.'),
 p('[4] Ronneberger, O., Fischer, P., and Brox, T. U-Net: Convolutional Networks for Biomedical Image Segmentation (2015). https://arxiv.org/abs/1505.04597 .'),
 p('[5] Xie, E. et al. SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers (2021). https://arxiv.org/abs/2105.15203 .'),
 p('[6] Woo, S. et al. ConvNeXt V2: Co-designing and Scaling ConvNets with Masked Autoencoders (2023). https://arxiv.org/abs/2301.00808 .'),
 p('[7] Xiao, T. et al. Unified Perceptual Parsing for Scene Understanding (2018). https://arxiv.org/abs/1807.10221 .'),
 p('[8] Qin, D. et al. MobileNetV4 - Universal Models for the Mobile Ecosystem (2024). https://arxiv.org/abs/2404.10518 . Public encoder: timm/mobilenetv4_conv_small.e2400_r224_in1k, revision 331fb803779522b685cf942e15f914fb6741c1eb.'),
 p('[9] OpenCV. Geometric Image Transformations: getPerspectiveTransform and warpPerspective. https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html .'),
 p('[10] Scikit-learn. HistGradientBoostingClassifier, version 1.7 documentation. https://scikit-learn.org/1.7/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html .'),
 sub('Frozen study identifiers'),
 code('Translucent ZIP SHA-256:\ne727cb5132cba8c0df8e47942914f33e36f437de19d00c66d51f9e4674b4f6e3\nPixel split fingerprint:\n79fcbbef5e180ef88fd8bd6ba901003a66d8a1ef3df87109fa8e896674f608d1\nPVSDL revision:\nadb5be58b27d58f3631496df187817380b0b75de\nScreening data fingerprint:\nf13cef5d31563286dc8df53d64b1a89b6a7fa8b42a0e6bb24bd07676c7621eb0'),
 p('All study performance values above come from the saved local result JSON files, not the cited papers. Dataset and model rights are retained by their respective owners. This report does not assert commercial licensing of individual downloaded photographs.'),
)

def build():
    fonts=Path('C:/Windows/Fonts')
    for name,file in [('StudyTimes','times.ttf'),('StudyTimes-Bold','timesbd.ttf'),('StudyTimes-Italic','timesi.ttf'),('StudyTimes-BoldItalic','timesbi.ttf')]:pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    pdfmetrics.registerFontFamily('StudyTimes',normal='StudyTimes',bold='StudyTimes-Bold',italic='StudyTimes-Italic',boldItalic='StudyTimes-BoldItalic')
    body=ParagraphStyle('Body',fontName='StudyTimes',fontSize=11,leading=14.2,spaceAfter=8,splitLongWords=True)
    heading=ParagraphStyle('Heading',parent=body,fontName='StudyTimes-Bold',fontSize=19,leading=23,spaceAfter=17)
    title=ParagraphStyle('Title',parent=heading,fontSize=27,leading=32,spaceBefore=24,spaceAfter=24)
    small=ParagraphStyle('Small',parent=body,fontSize=9.2,leading=11.8,spaceAfter=9)
    substyle=ParagraphStyle('Sub',parent=body,fontName='StudyTimes-Bold',fontSize=12.5,leading=16,spaceBefore=7,spaceAfter=8)
    cell=ParagraphStyle('Cell',parent=body,fontSize=9.4,leading=11.8,spaceAfter=0)
    mono=ParagraphStyle('Code',fontName='Courier',fontSize=7.2,leading=10.5,spaceAfter=11,textColor=colors.HexColor('#294f3a'))
    story=[];markdown=['# '+pages[0][0],'']
    for number,(name,blocks)in enumerate(pages):
        if number:story.append(PageBreak());markdown+=['','---','','# '+name,'']
        story.append(Paragraph(html.escape(name),title if number==0 else heading))
        for kind,value in blocks:
            if kind=='p':story.append(Paragraph(value,body));markdown+=[re.sub('<[^>]+>','',value.replace('<br/>','\n\n')),'']
            elif kind=='sub':story.append(Paragraph(html.escape(value),substyle));markdown+=['## '+value,'']
            elif kind=='code':story.append(Paragraph(html.escape(value).replace('\n','<br/>'),mono));markdown+=['```text',value,'```','']
            elif kind=='table':
                headers,rows,widths=value;data=[[Paragraph('<b>'+html.escape(str(x))+'</b>',cell)for x in headers]]+[[Paragraph(html.escape(str(x)),cell)for x in row]for row in rows]
                t=Table(data,colWidths=widths or [468/len(headers)]*len(headers),repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf0e7')),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#53745b')),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#ced8ce')),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));story+=[t,Spacer(1,11)]
                markdown+=['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(str(x)for x in row)+' |'for row in rows]+['']
            elif kind=='fig':
                file,caption,maxheight=value;path=SUB/'figures'/file;w,h=ImageReader(str(path)).getSize();scale=min(468/w,maxheight/h);story.append(KeepTogether([Image(str(path),width=w*scale,height=h*scale),Spacer(1,6),Paragraph(html.escape(caption),small)]));markdown+=['!['+caption+'](figures/'+file+')','']
    def footer(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#c9d2c7'));canvas.line(72,51,540,51);canvas.setFont('StudyTimes',8.5);canvas.setFillColor(colors.HexColor('#596b5a'));canvas.drawString(72,38,'Arkaprava Ghosh | SolarSight | WCTE');canvas.drawRightString(540,38,str(doc.page));
        if doc.page>1:canvas.setFont('StudyTimes-Italic',8);canvas.drawString(72,757,'Computer vision for solar-panel soiling coverage assessment')
        canvas.restoreState()
    path=OUT/'SolarSight_Technical_Report.pdf';doc=SimpleDocTemplate(str(path),pagesize=(612,792),rightMargin=72,leftMargin=72,topMargin=61,bottomMargin=65,title=pages[0][0],author='Arkaprava Ghosh');doc.build(story,onFirstPage=footer,onLaterPages=footer)
    (SUB/'TECHNICAL_REPORT.md').write_text('\n'.join(markdown),encoding='utf-8')
    reader=PdfReader(str(path));print('PDF',path,'pages',len(reader.pages),'planned sections',len(pages));print('All pages have text:',all(len(p.extract_text()or'')>100 for p in reader.pages))
if __name__=='__main__':build()
