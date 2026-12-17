# SolarSight: using the working model

## Start

On this computer run `./segmentation-study/start-solarsight.ps1` from the project root. Open http://127.0.0.1:4180 . The existing plain Python environment is reused. No Anaconda, account, paid API, GPU or training is required for prediction.

On another Windows computer, extract the submission ZIP, install Python 3.12, and run `./segmentation-study/setup-solarsight.ps1` once with Internet access. Then run `./segmentation-study/start-solarsight.ps1`. These scripts do not change Windows execution-policy settings. If script execution is restricted, use the equivalent commands in RUNBOOK.md.

## Assess a photograph

1. Choose a JPG, PNG or WebP image, drag it into the photograph area, or try one of four examples: source benchmark, real dust photograph, published real-panel reference, or known model disagreement. Maximum upload is 8 MB and 20 megapixels. The stock photograph and selected publication examples are diagnostics, not hidden tests.
2. **Entire image** is the default. It measures stain pixels divided by every image pixel, including background. For panel-area coverage, use a close crop or select the panel corners.
3. **Select four panel corners** is optional. Click the four outer corners of one flat rectangular panel in any order. Drag a point to adjust it, or use numeric coordinates. Undo, Reset and Use image corners are available. Four distinct convex outer points are required.
4. Leave **Balanced** selected for coverage estimation. The optional **Sensitive** setting under Detection options increases pixel recall, with more false positives and larger measured coverage error on the source test. Changing a setting invalidates the previous display; click Analyse again.
5. Click **Analyse photograph** or **Analyse this area**. The result gives estimated coverage, assessed scope, an overlay, binary mask, raw mask before screening, the assessed area and a projection onto the original photo. The comparison slider reveals the image under the overlay.
6. Download the overlay or **Assessment details** JSON. A saved-result URL reopens the photograph, selected points, settings and result while that local output folder exists. Print report opens the browser's print dialog.

## Interpret the result

`Coverage = 100 × predicted stain pixels / assessed pixels`.

In four-corner mode the photograph is rectified first, then the fraction is measured. This is a planar area ratio only if the selected corners correspond to a flat rectangular surface and lens distortion is negligible. It does not reconstruct missing panels, curved surfaces or metric square metres.

The image screening model can suppress a dense mask on a predicted clean image. Its score is a prediction, not calibrated certainty. If it suppresses a raw mask of at least 0.5%, the main result says **Review**, the percentage is withheld, and no cleaning-threshold decision is issued. Inspect Before screening. The app applies this display policy to earlier saved disagreements too. It does not replace the disputed result with the unverified raw percentage. Historically, the forced-rule system missed 22 of 114 dirty publisher test photographs.

The quality card compares identity, horizontal flip, vertical flip and 180-degree rotation. Its minimum/maximum percentage and spread show transformation sensitivity. These are **not confidence bounds**. Large changes, inconsistent mask locations and screening disagreement are flagged; stable predictions can still be wrong. The identity estimate is unchanged by running these checks.

For software integration, use `reportableCoveragePct` only when `coverageReportable` is true. On disagreement it is null. `coveragePct` is retained as a historical forced-rule mask count for reproducibility and must not override the reportability flag.

The 10% review flag is an adjustable demonstration policy. It is not a scientifically validated cleaning-cost threshold, power-loss estimate or maintenance instruction. Fine dust, reflections, shadows, bird droppings, watermarks, unusual coatings and unfamiliar scenes can still cause errors. No independent real-photo stain-mask benchmark has established the true percentage accuracy on arbitrary uploads.

## Demonstrating the project

Start with Try benchmark image: the app displays both its estimate and the existing author reference (5.01% versus 5.63% in default whole-image mode). Switch to four corners, select a smaller region and analyse again; the author reference is transformed by the same geometry. Explain that changing the denominator changes coverage. The published reference example compares against a raster mask extracted from Go et al., Figure 16: it is a limited approximate real-panel reference, not original-camera pixel truth. The known disagreement example shows why a plausible-looking 0% must sometimes be withheld. The ordinary real-dust example has no true pixel reference. Model evidence separates these scopes and retains failed experiments.

## Troubleshooting

- A cold first prediction may take longer while model weights load. The browser reports a timeout after 60 seconds; retry after checking the terminal. Overlapping inference returns a clear busy message.
- If an image has almost no surface detail, the model abstains. Retake or choose a clearer photograph.
- If a quadrilateral is rejected, move its corners farther apart and ensure all four lie on the outside boundary. Use a close panel view.
- If port 4180 is occupied, run `start-solarsight.ps1 -Port 4181` and open the new address.
- Outputs are saved locally under `segmentation-study/runs/app/`. This is a loopback research application, not an authenticated Internet service.

## Existing-mask real-image extension - 14 December 2026

Use **Try real UAV panel** to load the median-reference Dirt test crop and select the **Real UAV panel coverage (research)** profile automatically. Then click Analyse photograph. The existing author mask supplies a reference percentage only for this demonstration. For uploads choose a close panel image or optionally select four outer corners; no brush labels are needed. Detection options retains the older Balanced and Sensitive profiles. The result and JSON disclose target scope; a zero is a model estimate, not proof of a clean panel. Orientation ranges remain sensitivity diagnostics, not confidence intervals. The adjustable review threshold remains illustrative.

Validation-selected UAV system: **segformer_b0_bce_dice_area**. Matched test N=628 crops /159 approximate similarity components: category-macro, group-balanced area MAE **0.753 pp**, Dice **0.8344**. Earlier complete Balanced on the same crops: **7.301 pp**, Dice **0.1669**. Ordinary frame-weighted selected-model MAE: 0.966 pp. These are different weightings, not conflicting scores.

This is a real-camera, author-ROI-assisted panel-crop benchmark, not arbitrary full-scene or unseen-site accuracy. Numeric release crops lack a verified original capture-session crosswalk. Metadata confirms sub-second sequence frames. Similarity grouping removes detected overlap but can leave correlated configurations. Source ignore label255 is excluded by an automatically derived, fully labelled centred rectangle; this is supervised validity geometry and can remove edge deposits. Percentage is visible projected pixel fraction, not calibrated physical area, material mass, power loss or economically optimal cleaning need.
