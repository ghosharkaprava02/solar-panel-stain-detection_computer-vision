"""Record spacing review and refresh delivery notes after rendering."""
import hashlib
import json
from pathlib import Path
import pdfplumber

HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent
BUILD=WORK/'tmp/pdfs/masters-report'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
baseline=json.loads((HERE/'initial-render-review.json').read_text())
changed=[n for n in range(1,41) if sha(BUILD/'render'/f'page-{n:02d}.png')!=baseline['hashes'][f'page-{n:02d}.png']]
(HERE/'changed-pages.json').write_text(json.dumps(changed),encoding='utf-8')
before=json.loads((HERE/'before-peer-cover-render-hashes.json').read_text())
changed_peer=[n for n in range(1,41) if sha(BUILD/'render'/f'page-{n:02d}.png')!=before[f'page-{n:02d}.png']]
assert all(n<=8 or n==31 for n in changed_peer),changed_peer
with pdfplumber.open(BUILD/'Dissertation.pdf') as doc:
    assert len(doc.pages)==40
    positions=[]
    for n in [2,3,4,5,7,8]:
        p=doc.pages[n-1]
        chars=[c for c in p.chars if c.get('text','').strip()]
        positions.append({'page':n,'topText':round(min(c['top'] for c in chars),2)})
    assert all('Generative AI Assistance Statement' in (doc.pages[n-1].extract_text() or '') for n in [3,5])
    assert 'Devashish' in doc.pages[2].extract_text()
    print('Front-matter top positions:',positions)
review={'date':'2026-12-17','physicalPages':40,'heading':'Generative AI Assistance Statement','tool':'GPT','friends':['Viraj','Abhishek','Kashif','Puneet','Shivam','Venkata Prakash','Devashish'],'frontMatterHeadingPositions':positions,'changedPagesFromPreviousReviewedReport':changed_peer,'frontMatterVisuallyReviewed':[2,3,4,5,6,7,8],'numberedChapterSourceUnchanged':True,'spacingChange':'Removed 50 pt extra top skip and reduced 80 pt combined post-heading skip to 24 pt in front matter only. Original margins, Sonny rules and type retained.','allResearchChaptersAndFrozenResultsUnchanged':True}
(HERE/'FRONT_MATTER_REVIEW.json').write_text(json.dumps(review,indent=2),encoding='utf-8')
roles=json.loads((HERE/'ACKNOWLEDGEMENT_ROLE_SOURCES.json').read_text())
roles['personalDetailsFromUser'] += [s for s in [
    'Professor Rengaswamy made time to guide the student despite his hectic schedule',
    'IIT Madras friends Viraj, Abhishek, Kashif, Puneet, Shivam, Venkata Prakash and Devashish each taught the student a great deal'
] if s not in roles['personalDetailsFromUser']]
(HERE/'ACKNOWLEDGEMENT_ROLE_SOURCES.json').write_text(json.dumps(roles,indent=2),encoding='utf-8')
readme='''# Template-based master's report

Final deliverables:

- [40-page PDF](../../output/pdf/SolarSight_Masters_Project_Report_Final.pdf)
- [Editable LaTeX source ZIP](../../output/reports/SolarSight_Masters_Report_LaTeX_Source_Final.zip)
- [Verification record](REPORT_VERIFICATION.json)

The supplied generic template retains its A4, 10 pt, one-sided layout, Sonny heading design, Roman/Arabic numbering, ten chapters, bibliography and two appendices. The 40-page limit includes all front matter, references and appendices. Four figures, ten tables, one algorithm and twelve references are included.

The cover follows the supplied peer report's measured logo positions and sizes. It uses Joint MSc in Data Science, Arkaprava Ghosh, UoB ID 3103993, IITM roll DA25C003, and both supervisors. It says "Dissertation submitted for" without "partial fulfilment". The peer's research content and originality certification were not copied.

First-person acknowledgements thank the supervisors, WCTE colleagues, the author's mother, and Viraj, Abhishek, Kashif, Puneet, Shivam, Venkata Prakash and Devashish. Official roles and sources are retained in ACKNOWLEDGEMENT_ROLE_SOURCES.json; personal thanks follow the user's account. A brief Generative AI Assistance Statement identifies GPT and the assistance provided. Front-matter heading gaps were reduced consistently at the user's request while retaining the template's rules, type and margins. Numbered chapter styling is unchanged.

The existing verified nine-page paper supplies the scientific evidence. Numerical tables, macros, frozen evidence and all ten research chapters remain unchanged by these front-matter edits. No training, model inference, application changes or external submission was performed. The separate nine-page paper is preserved.

build_report.py generates the source. make_report_figures.py builds figures from frozen evidence. Compile source/Dissertation.tex with Tectonic or XeLaTeX/BibTeX, render with Poppler, then run finalize_report.py to check and export. Checks cover page count, citations, font embedding, character bounds, logo geometry, source hashes and ZIP integrity. Initial pages and subsequent changed renders have been visually reviewed.
'''
(HERE/'README.md').write_text(readme,encoding='utf-8')
f=HERE/'finalize_report.py'
t=f.read_text(encoding='utf-8').replace("A one-sentence GPT assistance statement is included on the acknowledgements page at the user's latest request.","A one-sentence Generative AI Assistance Statement identifies GPT and its uses on the acknowledgements page. Front-matter headings retain the Sonny rules with compact, consistent spacing; numbered chapter styling is unchanged.")
f.write_text(t,encoding='utf-8')
print('Changed pages from initial review:',changed)
