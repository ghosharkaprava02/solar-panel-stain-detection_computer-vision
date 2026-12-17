# SolarSight master's project report: editable sources

This is the completed University of Birmingham generic report template: A4, 10 pt, one-sided report class, Sonny chapter headings, front matter, ten chapters, bibliography and two appendices. The exported report is 40 physical pages including all front matter and appendices. It contains four figures, ten tables, one inference algorithm and twelve references.

Open `Dissertation.tex` as the main document. Use **XeLaTeX** with BibTeX (for example, choose XeLaTeX in Overleaf), or use Tectonic, which runs bibliography processing automatically. All report illustrations and numerical table sources needed for compilation are included. The underlying training datasets and model weights are not needed to compile this document and are not included in this source package.

Standard build with an installed TeX distribution:

    xelatex Dissertation.tex
    bibtex Dissertation
    xelatex Dissertation.tex
    xelatex Dissertation.tex

Or:

    tectonic Dissertation.tex

The supplied template's hard-coded PDFTeX driver was removed to permit XeLaTeX/Tectonic. Latin Modern retains the Computer Modern appearance while providing searchable Unicode text. The joint-programme cover follows the supplied peer report: its two original embedded institutional logos are placed at the same measured positions and sizes. The user confirmed Joint MSc in Data Science and supplied UoB ID 3103993 and IITM roll DA25C003. The cover says "Dissertation submitted for" without "partial fulfilment" and lists both supervisors. December 2026 is retained. The user requested a concise Honour Code, which states ownership and acknowledges GPT's implementation, scripting and report contributions without claiming independent human coding or verified review of every output. No signature or sponsorship award was invented. The reproducibility appendix gives the GitHub URL, repository contents and application run instructions; the user reports that the primary supervisor accepted GitHub instead of GitLab. Front-matter headings retain the Sonny rules with compact, consistent spacing; numbered chapter styling is unchanged.

The data, model choices, primary numerical results and limitations match the retained research-paper evidence. Additional text explains the measurement workflow, verification, worked metric arithmetic and proposed 3D extension; it does not invent completed experiments. The 3D system remains future work. This report does not certify institution-specific permissions or record an external submission.

The separate nine-page research paper is preserved. The report was generated without retraining or modifying the application. Its validation record is retained in the project under `segmentation-study/report-2026-12-17/REPORT_VERIFICATION.json`.
