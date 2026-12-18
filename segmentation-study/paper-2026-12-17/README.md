# Research paper — 17 December 2026

Final PDF: [Reviewed SolarSight research paper](../../output/pdf/SolarSight_Research_Paper_Arkaprava_Ghosh_Reviewed.pdf). The earlier eight-page PDF is preserved separately.

Nine pages in the genuine ACM `acmart` SIGCONF template with `nonacm` mode. Seven tables, three scientific figures, twelve cited references. The expanded version adds model configurations and a coverage-range/error analysis rather than padding. No invented venue, publication acceptance, copyright assignment or DOI. The user supplied no fixed page limit or supervisor-approved venue. The ACM conference layout is a working format for the course paper; supervisor confirmation remains appropriate under the supplied assignment brief.

Author: Arkaprava Ghosh, IIT Madras and University of Birmingham. Supervisors appear in first-person acknowledgements, primary first. The roll number is omitted because the supplied instructions do not require it. At the user's explicit request, the separate assistance declaration has been removed from the paper for discussion separately with the guide. No other manuscript content changed; pages 1–8 remain pixel-identical and the paper remains nine pages. See `DECLARATION_REMOVAL_VERIFICATION.json`.

`main.tex` loads `article.tex`. `prepare_paper.py` checks the frozen input hashes, recorded component separation and native-count arithmetic, independently reproduces all seven UAV systems' primary scores, and generates the numerical tables. `evidence-audit.json` records these checks. Existing training results, datasets, application defaults and earlier submission archives were not altered.

Build with a standard ACM-capable LaTeX installation, or the bundled Tectonic compiler:

```text
python prepare_paper.py
tectonic --untrusted --keep-logs main.tex
```

The first Tectonic run needs network access for its TeX bundle and ACM resources. The delivered PDF was compiled with the desktop's bundled Tectonic, exported into `tmp/pdfs/research-paper`, rendered with bundled Poppler, and visually checked on all nine pages. No additional training was performed to write this article. Reference metadata was checked against publisher, proceedings, repository and author pages. `polish_references.py` preserves the verified proceedings replacements in source.

`PAPER_VERIFICATION.json` records the delivered file hash, embedded fonts, page/figure/table/reference checks, final visual review and unchanged scientific evidence hashes. Its PDF text token count is only a diagnostic because text extraction can merge words.

`audit_manuscript.py` and `TECHNICAL_REVIEW.json` provide the extended 47-check review. The review reads 2,315 included native binary masks, verifies all 368 SoilingNet original Git blobs, reconstructs target validation selection, checks 18 recorded model results, and verifies the added descriptive counts. See [review notes](REVIEW_NOTES.md) for scope and unresolved academic requirements.

Before submitting, the author should read and understand the paper and discuss it with the supervisors, including whether additional experiments are required, as the course brief requests. No university upload, public data deposit or external paper submission was performed.

## Public code availability update - 18 December 2026

Added a short Code Availability section after the references with the public project repository: https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision . Removed the earlier "no public deposit" wording to distinguish the now-public code/models from the original image and annotation corpora, which remain with their authors. No scientific text, numerical results or reference entries changed. The paper remains nine pages; rendered pages 1-8 are pixel-identical, and the revised final page was visually checked. See GITHUB_AVAILABILITY_VERIFICATION.json. The named research-paper PDF is output/pdf/Research_Paper_Arkaprava_Ghosh_3103993.pdf under the workspace root.
