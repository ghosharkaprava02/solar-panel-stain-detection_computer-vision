# Pre-submission review — 17 December 2026

The revised paper is nine pages, with seven tables, three figures and twelve references. It uses the genuine ACM SIGCONF template. The existing models, application and experimental splits were not changed. New descriptive calculations use the saved test results; no model was retrained or reselected.

## Technical review

Forty-seven scripted checks passed. The record is `TECHNICAL_REVIEW.json`; `PAPER_VERIFICATION.json` describes the final PDF separately.

- Checked 2,315 included native binary reference masks for geometry, permitted binary values and stored positive fractions.
- Verified all 368 SoilingNet original image/label files against the pinned upstream Git blob identifiers, and verified the eight-class-to-binary remapping.
- Checked the source training-family composition, disjoint capture dates and exclusion of earlier validation/test dates from auxiliary fitting.
- Checked the saved measurements for four source systems, seven UAV systems and seven SoilingNet systems. Recalculated native coverage arithmetic, errors, mean overlap scores and the relationship between Dice and IoU. These checks use retained outputs; they do not constitute new independent inference or boundary annotation.
- Reconstructed each UAV checkpoint and threshold choice from the complete validation histories. Checked the global validation winner and refusal of unrestricted default promotion.
- Recalculated the category/group weighting of all seven UAV systems, separately from ordinary frame weighting.
- Inspected the retained 628-image deployment-parity audit: zero pixel-count differences, with 578 earlier Balanced results withheld under the current disagreement policy. This deployment run was not repeated during the writing review.
- Verified the added model counts, clean-reference composition, coverage range and individual error counts.

No inconsistency was found in the reported numerical results within these checks. This does not independently establish the correctness of author-drawn boundaries, site independence, arbitrary-image accuracy or the absence of every possible research limitation.

## Corrections and additions

1. Corrected the planar geometry explanation: an ideal rectangular plane mapped to a different destination rectangle undergoes constant affine stretching, so the destination aspect ratio alone does not change its area fraction. Corner errors, lens distortion, non-planarity, sampling and the model's response to stretching remain practical error sources. Metric dimensions are not inferred.
2. Explained exactly why the 42,840-pair source release yielded 1,029 fitting pairs: 49 training families, each with one source-photo candidate and 20 deterministically selected generated variants. The paper does not claim all archive pairs were used for fitting.
3. Clarified that the crop-retention medians describe preprocessing across all 3,145 pairs, not prediction accuracy.
4. Added the full model parameter-count table and explained why U-Net and SegFormer were retained for adaptation. Equal epoch counts are not equal computational budgets or proof of convergence.
5. Added a matched coverage scatter figure and error-range analysis. Test references span 0–19.66%, with median 4.82%; 147 are at least 10%, and none reaches 20%. There are 117 frame errors above 1 pp and 34 above 5 pp. These counts do not establish independent deployment failure probabilities.
6. Made clean-negative limitations explicit: 23 Paper crops and one Leaves crop, with no clean reference in the other three target categories.
7. Preserved the validation-selected system despite stronger descriptive test alternatives. The area-loss result remains mixed; no statistical superiority, power-loss validation or working 3D system is invented.
8. Rewrote the supervisor acknowledgements in the author's first person. Separated the assistance declaration from those acknowledgements.
9. Completed the SolarFormer++ journal volume, issue and pagination, clarified asterisks in table captions, and repaired title/name/acknowledgement wrapping. Final pages were checked visually, including figures, equations and references.

## Match to the supplied UOB brief

| Requirement | Status |
|---|---|
| Research paper based on completed project work | Covered, with methods, experiments, limitations and references |
| Appropriate journal/conference format and length | ACM SIGCONF working format; nine substantive pages; no module page limit was supplied |
| ACM-style references | Numbered citations, full author names where known, titles, publication information and direct source/DOI links |
| PDF submission | Final local artifact is a PDF with embedded fonts |
| Supervisor consultation on venue | Not independently verified; cannot be replaced by a formatting check |
| Review feedback and discuss further experiments | Paper distinguishes completed and proposed experiments; the required supervisor discussion remains an author/supervisor step |
| Module-specific AI permission/declaration details | Not stated in the brief supplied by the user; permission remains unconfirmed |

The ACM SAC author kit provides an applied-computing length reference of eight pages with up to two additional pages. It is a working format reference, not a claim that SAC is an approved or chosen submission venue: [SAC author kit](https://www.sigapp.org/sac/sac2027/authorkit.php).

The linked ACM central reference-formatting page could not be retrieved directly by the web tool. Its reference conventions were cross-checked against the ACM template and an official ACM conference reference guide: [ACM reference styles](https://ht.acm.org/ht2026/open-calls/submission-instructions/reference-styles-for-acm-papers/).

## Assistance disclosure

The technical-review version initially included a separate declaration based on [UOB's published acknowledgement guidance](https://www.birmingham.ac.uk/libraries/education-excellence/gai/acknowledging-gai-by-students). Subsequently, the user explicitly requested removal of that declaration and stated that disclosure would be discussed separately with the guide. Only that source block was removed. The paper remains nine pages, and pages 1–8 remain pixel-identical. The first-person supervisor acknowledgements are unchanged. This edit does not represent a new assessment-policy or permission determination.

No university upload, external submission, supervisor contact or meeting was performed. Formatting and technical checks cannot guarantee a mark, venue acceptance or full compliance with requirements that have not been supplied.
