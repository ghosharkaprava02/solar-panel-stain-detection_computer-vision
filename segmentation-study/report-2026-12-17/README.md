# Template-based master's report

Final deliverables:

- [40-page PDF](../../output/pdf/SolarSight_Masters_Project_Report_Final.pdf)
- [Editable LaTeX source ZIP](../../output/reports/SolarSight_Masters_Report_LaTeX_Source_Final.zip)
- [Verification record](REPORT_VERIFICATION.json)

The supplied generic template retains its A4, 10 pt, one-sided layout, Sonny heading design, Roman/Arabic numbering, ten chapters, bibliography and two appendices. The 40-page limit includes all front matter, references and appendices. Four figures, ten tables, one algorithm and twelve references are included.

The cover follows the supplied peer report's measured logo positions and sizes. It uses Joint MSc in Data Science, Arkaprava Ghosh, UoB ID 3103993, IITM roll DA25C003, and both supervisors. It says "Dissertation submitted for" without "partial fulfilment". The peer's research content and originality certification were not copied.

First-person acknowledgements thank the supervisors, WCTE colleagues, the author's mother, and Viraj, Abhishek, Kashif, Puneet, Shivam, Venkata Prakash and Devashish. Official roles and sources are retained in ACKNOWLEDGEMENT_ROLE_SOURCES.json; personal thanks follow the user's account. A brief Generative AI Assistance Statement identifies GPT and the assistance provided. Front-matter heading gaps were reduced consistently at the user's request while retaining the template's rules, type and margins. Numbered chapter styling is unchanged.

The existing verified nine-page paper supplies the scientific evidence. Numerical tables, macros, frozen evidence and all ten research chapters remain unchanged by these front-matter edits. No training, model inference, application changes or external submission was performed. The separate nine-page paper is preserved.

build_report.py generates the source. make_report_figures.py builds figures from frozen evidence. Compile source/Dissertation.tex with Tectonic or XeLaTeX/BibTeX, render with Poppler, then run finalize_report.py to check and export. Checks cover page count, citations, font embedding, character bounds, logo geometry, source hashes and ZIP integrity. Initial pages and subsequent changed renders have been visually reviewed.

The final submission review removed "automated checks" from the Generative AI Assistance Statement, avoided repeating Professor Rengaswamy's title, and removed all em dashes from the PDF. Paragraph widow/orphan protection repaired a stranded result value without changing scientific chapter text or figures. Both embedded logos match the reference PNG pixels. The full 47-check scientific audit was rerun successfully (2,315 native masks and 18 recorded system results). See FINAL_SUBMISSION_REVIEW.json. Only pages 1, 3 and 21-24 changed from the previously delivered 40-page report; these latest renders were inspected again.

On 18 December the user requested a concise Honour Code in the peer report's style and a GitHub reproducibility appendix. The primary supervisor's acceptance of GitHub instead of GitLab is user-reported. The revised statement acknowledges GPT's implementation, scripting and report contributions without claiming independent manual coding or personal review of every output. Appendix B gives the repository URL, contents, setup/start commands and evidence locations. Only physical pages 3, 5, 6, 8, 39 and 40 changed from the previous final PDF; the other 34 renders and all ten scientific chapter source hashes are unchanged. See HONOUR_GITHUB_VERIFICATION.json. The complete snapshot is published at https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision/commit/efd8dec4e2d9c046b0268e8d4afaf00583b46a4c.
