# SolarSight: explanation for the guide

Arkaprava Ghosh
Walmart Center for Tech Excellence
Master's project review - 14 December 2026

## An opening you can say

My project uses computer vision to estimate the visible stain or obstruction coverage of a solar-panel region. Instead of only saying that an image is dirty, the model produces a map showing which pixels appear affected. I count the predicted affected pixels and divide by the pixels in the stated assessment region to get a percentage.

I began with a U-Net prototype and then compared four segmentation systems on the same source-data split. U-Net had the strongest validation Dice, so I kept it as the original selected system. I also found that whole-image clean/dirty labels cannot validate an area percentage. To address that limitation, I acquired a substantially larger real-UAV release with existing author masks and ran a separate matched comparison of U-Net and SegFormer, including an area-aware loss.

The real-UAV study uses 628 held-out crops in 159 approximate similarity groups. The validation-selected system is segformer_b0_bce_dice_area. On those same crops, category- and group-balanced area error is 0.75 percentage points, compared with 7.30 for the earlier complete Balanced system. I report overlap as well, because a correct total area can still be in the wrong location.

The website demonstrates the result with an overlay, the stated denominator and an optional four-corner panel selection. The present evidence covers a limited set of real panel crops. Generalization to unseen sites, wide scenes and physical 3D surface area remains future work.

## The one-sentence explanation

I compare segmentation models, check their masks against existing references, and convert the predicted affected area into a transparent, inspectable coverage percentage.

Use the presentation for the main discussion. Use this guide for the reasoning behind each slide. A defensible explanation states the evidence and its limits precisely. It cannot prevent a guide from asking reasonable research questions.

# 1. Exactly what has been completed

Completed work | What it establishes
Original U-Net prototype and JS inspector | Synthetic data, perspective correction, masks, overlays and percentage arithmetic. Older evaluation defects are recorded, so its archived accuracy claims are not final evidence.
Four-model segmentation pilot | U-Net/ResNet34, SegFormer-B0, UPerNet/ConvNeXt V2 Atto and UPerNet/MobileNetV4 on one frozen source split.
Real-image screening | Frozen MobileNetV4 features plus a trained logistic head distinguish whole-image clean/dirty appearance. This does not supply pixel truth.
Coverage diagnostics | Published photo/mask figures, controlled rendering and separate microscopy comparisons. Rejected experiments remain recorded.
SoilingNet re-evaluation | 184 original masked photographs, date-held-out training, two architectures and two seeds.
De-Solar UAV extension | 3,145 existing author-mask pairs audited. Four fixed target training candidates, validation lock, held-out scoring, category and group metrics.
Working product and records | Upload, optional corner framing, overlays, JSON, saved reruns, reference examples, protocols, histories and project tracker.

## What is my contribution?

The contribution is the end-to-end measurement and evaluation pipeline: matching usable public labels to the research question, handling inconsistent mask codes, reducing repeated-frame leakage, comparing systems under frozen rules, adding and testing an area-loss objective, and exposing the estimate and limitations in a working application. The project does not claim to invent U-Net, SegFormer or a new state-of-the-art architecture.

## What is not a completed result?

A general 3D portal, validated square-metre measurement, independent multi-site accuracy and an economically calibrated cleaning policy remain future research. Public download access does not by itself establish broad rights to redistribute every source image.

# 2. Data, labels and why each is used

Dataset / reference | Size and role
Initial generated prototype | 400 generated images and masks, with clean, dust, droppings and mud appearances. Engineering development, not real-world accuracy.
Translucent author archive | 42,840 image/mask pairs in the archive, mostly generated variants. Prepared pilot: 49 training families expanded to1,029 pairs, 14 validation and 21 test families. 84 source families in total.
PVSDL publisher images | 1,700 original publisher images, 1,695 retained. Screening split 1,186/254/255. Whole-image labels only. Prior diagnostic/test exposure is disclosed.
SoilingNet originals | 184 original 192x192 photographs and 8-class masks.121/36/27 by capture dates. DeepSolarEye controlled setup, shared origin with earlier source data.
De-Solar / SolarFormer++ | 3,145 type-specific UAV pairs. Exclude 1,014 train frames related to test. Retained 1,180/323/628 and 482/160/159 approximate similarity groups.
Additional diagnostics | 302 exported UAV images with boxes support localization only. Seven published raster-mask examples and eight microscopy references support separate limited checks.544/136/136 rendered composites test an unsuccessful auxiliary method.

## No annotation from my side

The source authors already supplied the masks. Our scripts pair files, decode class IDs and derive consistent binary labels. Neither the student nor the model invents test reference masks. The fact that the original authors annotated the data is compatible with requiring no new annotation from the student.

## Why not use every image found online?

A photograph without a trustworthy pixel mask cannot measure true coverage error. A box includes clean pixels around a deposit. A pseudo-mask measures agreement with another model. The primary evaluation therefore uses existing author obstruction masks, while class labels and synthetic support retain their separate meanings.

# 3. Types and the pixel decision

## What are the types?

De-Solar has Dirt, Droppings, Branch, Leaves and Paper folders. Dirt and droppings describe the narrower stain task. The other folders describe visible maintenance obstructions. The current network merges these into one positive foreground class. It outputs stain/obstruction versus other assessed pixels. It does not identify five material classes at every pixel.

SoilingNet originally has background, clean panel and six stain-appearance classes. We merge classes 2 through 7 into stain. DeepSolarEye used controlled materials, so some names describe visual appearance rather than verified natural material origin.

## How is every pixel classified?

1. Read the assessed RGB region and resize it to the model input. The real-UAV study uses 192x192. Normalize the red, green and blue channels using the recorded ImageNet means and standard deviations.

2. The encoder learns visual features at different scales. The segmentation decoder converts them into one dense score map. A pixel decision uses surrounding context such as texture, edges and panel appearance. It is not a fixed rule saying that a particular colour is always dirt.

3. A sigmoid changes each score into a number between 0 and 1: p=1/(1+exp(-score)). Resize this continuous map back to the native assessed region with bilinear interpolation. Set mask=1 if p is at least the validation-selected threshold, otherwise 0.

The selected UAV threshold is 0.6. A probability of 0.8 therefore becomes positive. The threshold is chosen on validation and stays fixed during held-out evaluation. The score is not a calibrated confidence statement.

## How do we interpret the original mask files?

Dirt, Droppings and Branch: 1 means panel, 2 means obstruction. Leaves and Paper: 0 means panel, 1 means obstruction.255 means ignore in both cases. A universal threshold of 128 would misinterpret these labels. Preparation applies the folder-specific mapping, verifies native dimensions and checks every source pair.

Training masks use nearest-neighbour resizing so interpolation does not create new class IDs. Native reference pixels define evaluation percentages. Enlarging a low-resolution prediction does not recreate fine deposits absent from the input.

# 4. Models, training and fair selection

System | Why compare it?
U-Net / ResNet34 | A strong spatial baseline. Skip connections combine fine image detail with deeper features. It continues the original project.
SegFormer-B0 | A compact transformer encoder with a segmentation head. It tests a different representation and broader contextual features.
UPerNet / ConvNeXt V2 Atto | A modern convolutional encoder with a multi-scale pyramid decoder. It tests a different system design.
UPerNet / MobileNetV4 | A compact backbone useful for constrained deployment. MobileNetV4 also supplies features to a separate old image-screening head.

The initial pilot uses the same grouped source split and six-epoch, 128-input budget. Pretraining and model capacity differ, so it compares complete systems. It does not isolate the decoder or prove a universal architecture ranking.

## Why fine-tune two models in the real-UAV extension?

U-Net is the selected source baseline. SegFormer provides a compact alternative with a different encoder family. Each receives standard loss and area-aware loss, making four target candidates. This bounded comparison tests the coverage objective on available CPU resources. The two remaining architectures retain their initial results and are not falsely described as retrained on De-Solar.

The real-UAV runs use copied source-trained checkpoints, not training from random weights. All use seed 42,192 input, batch 8, six epochs and AdamW at 0.0001. Freeze the encoder for two epochs, then fine-tune all layers for four. Joint flips/rotations and modest brightness variation apply only to training.

Standard loss=.5 binary cross-entropy+.5 soft Dice. BCE penalizes wrong pixel decisions. Dice encourages foreground overlap. Area-aware loss adds the absolute difference between soft predicted foreground fraction and training-mask fraction. It can improve the count without guaranteeing correct localization, so Dice remains a selection guard.

One frame from each of 482 target training groups enters each epoch, with 121 SoilingNet training originals and 49 old training originals. All1,180 target training crops remain eligible, but six epochs need not sample every one. Related groups and all previous validation/test dates stay outside fitting.

# 5. What the model comparison actually says

Initial source system | Val Dice | Test Dice | Test area MAE (pp)
U-Net | 0.735 | 0.839 | 0.708
SegFormer | 0.661 | 0.830 | 0.882
UPerNet/ConvNeXt V2 | 0.698 | 0.850 | 0.660
UPerNet/MobileNetV4 | 0.644 | 0.770 | 1.249

U-Net wins the initial validation Dice. ConvNeXt V2 has a slightly stronger descriptive test result, but switching the selected model after seeing that test would bias the evaluation. Validation decides. Test measures the already locked system.

Real-UAV candidate | Test MAE (pp) | Test Dice
U-Net standard | 0.734 | 0.846
U-Net + area | 1.562 | 0.801
SegFormer standard | 0.728 | 0.841
SegFormer + area * | 0.753 | 0.834
Earlier complete Balanced | 7.301 | 0.167

* marks the validation-selected system. All real-UAV rows use the same 628 crops, category/group weighting and native references. Old Balanced uses its forced-rule mask counts for this full-cohort table. In the UI, some screening-suppressed results would instead be withheld.

The selected checkpoint is epoch 6, threshold 0.6. Its validation area MAE is 0.504 pp and Dice 0.816. Target eligibility requires Dice at least 0.60 and no worse than the original raw-U-Net value minus 0.02.

Global validation guards: targetCoverageGain15Percent: pass, targetDiceGuard: pass, sourceDiceGuard: fail, sourceAreaGuard: pass, publisherClassGuard: fail. The target-specific research profile remains optional. Its target score does not erase any old-domain regression.

SoilingNet is a separate full-photo task: selected segformer_b0_seed42,27 test images, MAE 0.874 pp, Dice 0.593. Its area score must not be pooled with the UAV crop score.

# 6. Percentage, metrics and cleaning decisions

## The exact coverage calculation

Coverage (%)=100 x number of predicted positive pixels / number of assessed pixels. For example, 120,000 stain pixels in a1,000,000-pixel assessed region gives 12%. The final binary mask supplies the numerator, not the sum of probability scores.

In Entire Image mode, all uploaded pixels form the denominator, including any sky/background. A close panel view is therefore preferable. Four-corner mode optionally selects a rectangular planar region and rectifies it before counting. This is framing assistance, not brush annotation.

Homography corrects planar perspective under suitable boundaries and rectangular/aspect-ratio assumptions. Significant lens distortion, wrong corners, multiple planes or a curved object can invalidate the area interpretation. A raw oblique image fraction is a projected fraction. Physical square metres require scale.

## How the De-Solar denominator is defined

Some author masks include ignored borders. Preparation uses only the existing validity mask to find a centred, approximately aspect-preserving rectangle with no ignored pixels. This is author-ROI-assisted evaluation. Its geometry is not an automatic panel-detector result. The crop can omit edge stains. One positive leaf test image loses its entire deposit, stays in the test, and has a clean assessed subregion.24 assessed test crops have clean references. A clean crop does not prove the whole module is clean.

## How do we check accuracy?

Area MAE averages the absolute difference between predicted and reference percentages, in percentage points.12% versus 10% has a2 pp error. Dice=2TP/(2TP+FP+FN), and IoU=TP/(TP+FP+FN). TP means correctly predicted stain, FP means a false stain and FN means missed stain.

Pixel accuracy can hide missed deposits. If 95% of the region is clean, predicting every pixel clean gets 95% accuracy and detects no stain. Area error can also hide a misplaced mask. This is why overlap and percentage error both appear in the study.

## When does the system recommend cleaning?

The current interface offers an adjustable illustrative review threshold, for example 10% coverage. That is a user policy, not a threshold learned from cleaning costs or electrical measurements. High/low coverage does not automatically mean a measured power-loss category. No universal economic cleaning claim is established.

# 7. Likely questions and direct answers

## Are the images real, or generated?
The project has several stages. The original prototype is generated. Translucent is mostly generated variants around 84 source families. SoilingNet uses original camera photographs with controlled deposition. The new primary extension uses author UAV photographs and existing masks. I identify each stage beside its results.

## Did you annotate all these masks?
No new annotation was required from me. I used the source authors' existing masks, verified pairing and label conventions, and converted them by script. Existing human reference labels remain the ground truth.

## What stops nearly identical frames entering train and test?
The new protocol groups exact or close perceptual-image/mask matches into connected components. It excludes 1,014 publisher-training frames connected to publisher-test images. It splits remaining whole groups. This reduces detected overlap but does not prove independent sites or remove every repeated configuration.

## How many independent test panels do you have?
I cannot infer that from these files. There are 628 test crops in 159 approximate visual groups. Source metadata shows sub-second frames, but numeric release crops lack a verified original-session mapping. I therefore describe a held-out release benchmark, not 628 independent panels or farms.

## Why U-Net when ConvNeXt is better in your table?
U-Net had the highest validation Dice and therefore won the predeclared selection. ConvNeXt's slightly higher test Dice is a descriptive outcome. Choosing by test would contaminate the evaluation.

## Why not use the latest and largest model?
The purpose is a controlled, reproducible coverage comparison. I include modern encoder families, then test two practical systems under the same target budget. A larger model needs compute, convergence and its own independent evaluation. Model size or recency alone cannot guarantee better coverage.

## Why is there both a classifier and a segmentation model?
The older pipeline uses a whole-image clean/dirty screen to reduce false positives. The dense network estimates the mask. The screen has no pixel reference. The new optional UAV research profile uses its target-trained segmentation without that old screen, and its separate scope is explicit.

# 8. Further questions, limitations and next work

## Can the model distinguish dust from bird droppings?
The present trained target has one binary output channel. It estimates their combined foreground fraction. Category-wise test results describe the source folders, not a deployed per-pixel material classifier.

## Does 0% mean definitely clean?
It means the mask predicts no positive assessed pixels. It does not prove cleanliness. The old pipeline withholds a disputed gated zero when screening suppresses a substantial dense mask. The optional target profile has no inherited screening head. Both still need overlay review and broader field validation.

## Does the orientation range give a confidence interval?
No. It checks sensitivity to flips and 180-degree rotation of the same image. Consistent predictions can all be wrong. The group-bootstrap interval is also descriptive because approximate components may remain correlated.

## Can the model work on any uploaded photograph?
The website accepts photographs, but validated accuracy has a narrower scope. It is strongest evidence for close De-Solar panel crops and the limited source-camera setting. Unseen installations, wide scenes, glare, subtle transparent dust and different cameras remain transfer tests.

## Are all models retrained on the new data?
No. Four systems have initial source-domain results. The target extension fine-tunes U-Net and SegFormer with two losses, four fixed runs in total. The additional SoilingNet study fits both architectures with two seeds. I keep the experiment budgets distinct.

## What would you do next, and how does 3D fit?
First obtain a genuinely separate site/session reference test and calibrated panel geometry. Multi-class or higher-resolution experiments need a new frozen protocol. For 3D, reconstruct or load a mesh, register camera views, project masks with visibility checks and fuse repeated observations. Sum stained face areas once and divide by assessed surface area. Leave unseen regions unknown.

## Is this publishable?
It supports a dissertation experiment with reproducible code and explicit limitations. Publication requires an appropriate contribution, related-work comparison, stronger independence and repeated-seed evidence. A one-seed crop study does not guarantee acceptance or establish state-of-the-art performance.

## What language and runtime does the product need?
The browser interface uses JavaScript. The current model backend uses Python/PyTorch with an ordinary virtual environment. Anaconda is not required. The portable launcher uses supplied checkpoints, so inference needs no retraining. The earlier inspector also supports ONNX inference in JavaScript.

# 9. What to show, and the final explanation list

## A short demonstration sequence

1. Open http://127.0.0.1:4180 . Choose Try real UAV panel. Explain that this loads a fixed held-out Dirt crop and the optional research profile. Click Analyse photograph.

2. Show the photograph, author reference and prediction overlay. State both percentages and point to the assessed region. Explain that ordinary uploads do not have an invented reference percentage.

3. Open the evidence section. Show the initial four-model comparison and the separate matched real-UAV comparison. State the test counts, area error unit and Dice. Explain why validation, not test ranking, chose the model.

4. If useful, select four corners and rerun. Explain the changed denominator and homography assumptions. Download the assessment JSON/overlay to show traceability. Switch the same image to Balanced to demonstrate the earlier system, without changing the reference.

## The clear list to remember

Goal: map visible stain/obstruction and estimate its fraction of a stated region.
Data: use existing author masks. Keep generated data, whole-image labels, box labels and real pixel references distinct.
Models: four initial segmentation systems. New real-UAV experiment: U-Net and SegFormer, each with standard and area-aware loss.
Training: fit on training only. Choose checkpoints/thresholds on validation. Evaluate locked candidates on test.
Pixel decision: context-based network score, sigmoid probability, native-size thresholded binary mask.
Types: Dirt, Droppings, Branch, Leaves and Paper contribute to one combined positive target.
Coverage: positive pixels divided by assessed pixels, multiplied by 100.
Quality: area MAE in percentage points plus Dice/IoU. Image accuracy alone is insufficient.
Selection: explain the predeclared validation rule. Never select a winner from the test table.
Product: upload, mask/overlay, optional corners, saved result and download.
Limits: author-assisted crops, approximate grouping, limited source diversity and illustrative cleaning policy.
Future: independent-site validation and geometry-aware 3D surface fusion.

## Reference trail

De-Solar: https://github.com/UARK-AICV/SolarFormerPlusPlus ; DOI 10.1109/TIA.2025.3574675.
SoilingNet: https://github.com/ThomasGust/SoilingNet .
Translucent: https://doi.org/10.3390/electronics13244859 .
PVSDL: https://huggingface.co/datasets/asdmd/PVSDL_DATASET .
Exact runs, manifests and thresholds: segmentation-study/runs, DATA_REGISTER.md, EXPERIMENT_LOG.md and PROJECT_TRACKER.md.
