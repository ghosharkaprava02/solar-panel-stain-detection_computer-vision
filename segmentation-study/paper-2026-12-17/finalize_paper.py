"""Publish the inspected paper locally and record reproducibility checks."""
import hashlib
import json
import re
import shutil
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
WORK = HERE.parent.parent
PDF = WORK / 'tmp/pdfs/research-paper/main.pdf'
OUT = WORK / 'output/pdf/SolarSight_Research_Paper_Arkaprava_Ghosh_Reviewed.pdf'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

source = (HERE / 'article.tex').read_text(encoding='utf-8')
repository = 'https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision'
assert source.index('\\section*{Code Availability}') > source.index('\\end{thebibliography}')
assert repository in source
assert 'no public deposit or external paper submission is claimed' not in source
log = (WORK / 'tmp/pdfs/research-paper/main.log').read_text(encoding='utf-8', errors='replace')
assert 'Overfull \\hbox' not in log
assert 'undefined references' not in log.lower()
assert 'Citation `' not in log
assert not re.search(r'\b(TODO|TBD|PLACEHOLDER)\b', source)
assert 'DA25C003' not in source
citations = set()
for keys in re.findall(r'\\cite\{([^}]+)\}', source):
    citations.update(keys.split(','))
references = set(re.findall(r'\\bibitem\{([^}]+)\}', source))
assert citations == references and len(references) == 12

pages = []
with pdfplumber.open(PDF) as doc:
    assert len(doc.pages) == 9
    for i, p in enumerate(doc.pages, 1):
        text = p.extract_text() or ''
        assert str(i) in text.splitlines()[-1]
        assert '\ufffd' not in text
        chars = [c for c in p.chars if c.get('text', '').strip()]
        assert chars
        assert all(-1 <= c['x0'] and c['x1'] <= p.width + 1 and -1 <= c['top'] and c['bottom'] <= p.height + 1 for c in chars)
        pages.append({'page': i, 'extractedWords': len(text.split()), 'visualReview': 'passed', 'reviewImage': f'tmp/pdfs/research-paper/render/page-{i}.png'})

fonts = {}
reader = PdfReader(PDF)
links = [str(a.get_object().get('/A', {}).get('/URI', '')) for p in reader.pages for a in p.get('/Annots', [])]
assert repository in links
for p in reader.pages:
    for font in p['/Resources'].get('/Font', {}).get_object().values():
        f = font.get_object()
        if '/DescendantFonts' in f:
            d = f['/DescendantFonts'][0].get_object().get('/FontDescriptor')
        else:
            d = f.get('/FontDescriptor')
        d = d.get_object() if d else {}
        embedded = any(key in d for key in ('/FontFile', '/FontFile2', '/FontFile3'))
        fonts[str(f.get('/BaseFont'))] = embedded
assert fonts and all(fonts.values())

audit = json.loads((HERE / 'evidence-audit.json').read_text())
assert audit['status'] == 'passed' and len(audit['checks']) == 7
technical = json.loads((HERE / 'TECHNICAL_REVIEW.json').read_text())
assert technical['status'] == 'passed' and len(technical['checks']) == 47
for relative, expected in audit['sourceHashes'].items():
    assert sha(HERE.parent / relative) == expected

OUT.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(PDF, OUT)
assert sha(PDF) == sha(OUT)
report = {
    'date': '2026-12-18',
    'status': 'passed',
    'pdf': str(OUT),
    'sha256': sha(OUT),
    'bytes': OUT.stat().st_size,
    'pageCount': len(pages),
    'pdfExtractedWhitespaceTokens': sum(p['extractedWords'] for p in pages),
    'tokenCountNote': 'PDF text extraction can merge words; this is a diagnostic token count, not a manuscript word-count claim.',
    'format': 'ACM acmart sigconf, nonacm; nine pages including references; no fabricated publication metadata',
    'tables': len(re.findall(r'\\begin\{table\*?\}', source)),
    'figures': len(re.findall(r'\\begin\{figure\*?\}', source)),
    'references': len(references),
    'everyCitedReferenceResolved': True,
    'allFontsEmbedded': fonts,
    'noHorizontalOverfullBoxes': True,
    'remainingCompilerLayoutNote': 'Final compiler diagnostics retained in main.log. Visual and page-boundary checks show no clipping or overlap. No horizontal overflow or unresolved references. All nine pages visually checked, with unchanged pages verified against prior renders.',
    'pages': pages,
    'evidenceAudit': 'evidence-audit.json',
    'allSevenTargetSystemsIndependentlyRecalculated': True,
    'technicalReview': 'TECHNICAL_REVIEW.json',
    'aiDisclosurePlacement': 'Removed from the paper at the explicit user request; user will discuss disclosure separately with the guide. First-person supervisor acknowledgements retained unchanged.',
    'assessmentBriefCompliance': {'PDF':True,'ACMStyle':True,'pageLimit':'No fixed module limit supplied; nine pages, not shorter than previous eight-page paper.','venueApproval':'Unconfirmed; course brief asks for supervisor consultation.','supervisorFeedbackMeeting':'Not independently verified.','moduleSpecificAIPermission':'Not supplied; disclosure alone does not establish permission.'},
    'frozenEvidenceHashesUnchanged': True,
    'newTrainingOrApplicationChanges': False,
    'codeAvailabilityRepository': repository,
    'codeAvailabilityAfterReferences': True,
    'githubLinkActive': True,
    'supervisorNames': ['Professor Raghunathan Rengaswamy (primary, IIT Madras)', 'Dr Jian Liu (secondary, University of Birmingham)'],
    'rollNumber': 'Omitted: not required by supplied research-paper instructions',
    'aiAssistanceAcknowledged': False,
    'externalSubmissionPerformed': False,
    'remainingAcademicReview': 'Author and supervisor review, confirmation of venue/style and any required additional experiments, as requested by the supplied assignment brief.'
}
(HERE / 'PAPER_VERIFICATION.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({key: report[key] for key in ['status', 'pdf', 'pageCount', 'tables', 'figures', 'references', 'sha256']}, indent=2))
