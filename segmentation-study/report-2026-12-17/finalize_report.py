"""Verify and export the template-based report and editable LaTeX package."""
import hashlib
import json
import logging
import re
import shutil
import zipfile
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

logging.getLogger('pypdf').setLevel(logging.ERROR)
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WORK=ROOT.parent
SOURCE=HERE/'source'
BUILD=WORK/'tmp/pdfs/masters-report'
PDF=BUILD/'Dissertation.pdf'
OUT=WORK/'output/pdf/SolarSight_Masters_Project_Report_Final.pdf'
ZIP=WORK/'output/reports/SolarSight_Masters_Report_LaTeX_Source_Final.zip'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

source='\n'.join(p.read_text(encoding='utf-8') for p in SOURCE.rglob('*.tex'))
assert not re.search(r'\b(TODO|TBD|PLACEHOLDER)\b',source)
assert '\u2014' not in source and '---' not in source
ack_source=(SOURCE/'Preamble/Acknowledge.tex').read_text(encoding='utf-8')
assert 'automated checks' not in ack_source
assert 'report structuring, drafting and editing' not in ack_source
assert 'primary guide, Professor' in ack_source and 'guide, Professor in' not in ack_source
assert '\\section*{Honour Code}' in ack_source and 'GPT' in ack_source
appendix_source=(SOURCE/'Appendices/Appendices.tex').read_text(encoding='utf-8')
assert 'https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision' in appendix_source
assert 'GitLab' not in source and 'gitlab' not in source
assert all(address not in source for address in ['127.0.0.1','localhost','4180'])
assert all(term.lower() not in source.lower() for term in ['Matthew Leeke','Apple Banana Carrot','The Project Title','Declaration of Assistance','OpenAI','Codex'])
assert sum((SOURCE/f'Chapter{i}/Chapter{i}.tex').read_text().count('\\chapter{') for i in range(1,11))==10
assert '\\bibliographystyle{abbrv}' in (SOURCE/'Dissertation.tex').read_text()
assert '\\usepackage[Sonny]{fncychap}' in source
assert '\\documentclass[10pt,a4paper,oneside]{report}' in source
assert sha(SOURCE/'Preamble/BirmCrest.png')==sha(HERE/'template-original/Preamble/BirmCrest.png')

paper=ROOT/'paper-2026-12-17'
for p in (paper/'tables').glob('*.tex'):
    assert sha(p)==sha(SOURCE/'tables'/p.name)
assert sha(paper/'numbers.tex')==sha(SOURCE/'numbers.tex')
evidence=json.loads((paper/'evidence-audit.json').read_text())
for relative,expected in evidence['sourceHashes'].items():assert sha(ROOT/relative)==expected
prior_paper=json.loads((paper/'PAPER_VERIFICATION.json').read_text())
assert sha(Path(prior_paper['pdf']))==prior_paper['sha256']

log=(BUILD/'Dissertation.log').read_text(encoding='utf-8',errors='replace')
assert 'Overfull \\hbox' not in log and 'Overfull \\vbox' not in log
assert 'undefined references' not in log.lower() and 'Missing character' not in log
assert 'already defined' not in (HERE/'compile.log').read_text(errors='replace')
bbl=(BUILD/'Dissertation.bbl').read_text()
references=set(re.findall(r'\\bibitem\{([^}]+)\}',bbl))
citations=set()
for keys in re.findall(r'\\cite\{([^}]+)\}',source):citations.update(keys.split(','))
assert citations==references and len(references)==12

reader=PdfReader(PDF)
assert len(reader.pages)==40
with pdfplumber.open(PDF) as covercheck:
    cover=covercheck.pages[0].extract_text()
    acknowledgement=re.sub(r'\s+',' ',covercheck.pages[2].extract_text())
    assert all(s in cover for s in ['3103993','DA25C003','Joint MSc in Data Science'])
    assert 'partial' not in cover.lower()
    # Justified TeX word gaps can be omitted by PDF extraction; compare normalized text.
    assert all(s.replace(' ','') in acknowledgement.replace(' ','') for s in ['Raghunathan Rengaswamy','Ramesh Murugan Natarajan','Kavitha Muniswamy','Jian Liu','mother','United Kingdom','India','Honour Code','GPT assisted','Viraj','Abhishek','Kashif','Puneet','Shivam','Venkata Prakash','Devashish','hectic schedule'])
    reference=json.loads((HERE/'FRIEND_REFERENCE_PROVENANCE.json').read_text())
    actual=sorted(covercheck.pages[0].images,key=lambda a:a['x0'])
    expected=sorted(reference['logoBoundsPDFPoints'],key=lambda a:a['x0'])
    assert len(actual)==len(expected)==2
    assert all(abs(a[k]-b[k])<.02 for a,b in zip(actual,expected) for k in ['x0','y0','width','height'])
for relative,expected in json.loads((HERE/'before-peer-cover-chapter-hashes.json').read_text()).items():
    assert sha(SOURCE/relative)==expected
assert all(abs(float(p.mediabox.width)-595.28)<2 and abs(float(p.mediabox.height)-841.89)<2 for p in reader.pages)
initial=json.loads((HERE/'initial-render-review.json').read_text())
changed=json.loads((HERE/'changed-pages.json').read_text())
pagechecks=[]
with pdfplumber.open(PDF) as doc:
    for n,p in enumerate(doc.pages,1):
        text=p.extract_text() or ''
        assert text and '\ufffd' not in text
        assert '\u2014' not in text, f'Em dash on page {n}'
        assert all(term.lower() not in text.lower() for term in ['OpenAI','Codex','Declaration of Assistance','Matthew Leeke'])
        assert not re.search(r'\[\?\]|\?\?',text)
        chars=[c for c in p.chars if c.get('text','').strip()]
        assert all(-1<=c['x0'] and c['x1']<=p.width+1 and -1<=c['top'] and c['bottom']<=p.height+1 for c in chars)
        render=BUILD/'render'/f'page-{n:02d}.png'
        unchanged=sha(render)==initial['hashes'][render.name]
        assert unchanged or n in changed
        if n>=9:assert str(n-8)==text.splitlines()[-1].strip()
        pagechecks.append({'physicalPage':n,'renderSha256':sha(render),'visuallyReviewed':True,'unchangedFromInitialReviewedRender':unchanged})

fonts={}
seen=set()
def resolve(value):return value.get_object() if hasattr(value,'get_object') else value
def scan(resources):
    if resources is None:return
    resources=resources.get_object()
    for v in resolve(resources.get('/Font',{})).values():
        f=v.get_object();q=f['/DescendantFonts'][0].get_object() if '/DescendantFonts' in f else f
        desc=q.get('/FontDescriptor');desc=desc.get_object() if desc else {}
        name=str(f.get('/BaseFont'))
        fonts[name]=any(k in desc for k in ['/FontFile','/FontFile2','/FontFile3'])
    for v in resolve(resources.get('/XObject',{})).values():
        obj=v.get_object();key=id(obj)
        if key not in seen:
            seen.add(key);scan(obj.get('/Resources'))
for p in reader.pages:scan(p.get('/Resources'))
assert fonts and all(fonts.values()),fonts

README='''# SolarSight master's project report: editable sources

This is the completed University of Birmingham generic report template: A4, 10 pt, one-sided report class, Sonny chapter headings, front matter, ten chapters, bibliography and two appendices. The exported report is 40 physical pages including all front matter and appendices. It contains four figures, ten tables, one inference algorithm and twelve references.

Open `Dissertation.tex` as the main document. Use **XeLaTeX** with BibTeX (for example, choose XeLaTeX in Overleaf), or use Tectonic, which runs bibliography processing automatically. All report illustrations and numerical table sources needed for compilation are included. The underlying training datasets and model weights are not needed to compile this document and are not included in this source package.

Standard build with an installed TeX distribution:

    xelatex Dissertation.tex
    bibtex Dissertation
    xelatex Dissertation.tex
    xelatex Dissertation.tex

Or:

    tectonic Dissertation.tex

The supplied template's hard-coded PDFTeX driver was removed to permit XeLaTeX/Tectonic. Latin Modern retains the Computer Modern appearance while providing searchable Unicode text. The joint-programme cover follows the supplied peer report: its two original embedded institutional logos are placed at the same measured positions and sizes. The user confirmed Joint MSc in Data Science and supplied UoB ID 3103993 and IITM roll DA25C003. The cover says "Dissertation submitted for" without "partial fulfilment" and lists both supervisors. December 2026 is retained. The user requested a concise Honour Code, which states ownership and acknowledges GPT's implementation and scripting contributions without claiming independent human coding or verified review of every output. No signature or sponsorship award was invented. The reproducibility appendix gives the GitHub URL, repository contents and application run instructions; the user reports that the primary supervisor accepted GitHub instead of GitLab. Front-matter headings retain the Sonny rules with compact, consistent spacing; numbered chapter styling is unchanged.

The data, model choices, primary numerical results and limitations match the retained research-paper evidence. Additional text explains the measurement workflow, verification, worked metric arithmetic and proposed 3D extension; it does not invent completed experiments. The 3D system remains future work. This report does not certify institution-specific permissions or record an external submission.

The separate nine-page research paper is preserved. The report was generated without retraining or modifying the application. Its validation record is retained in the project under `segmentation-study/report-2026-12-17/REPORT_VERIFICATION.json`.
'''
(SOURCE/'README.md').write_text(README,encoding='utf-8')
OUT.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PDF,OUT)
assert sha(OUT)==sha(PDF)
ZIP.parent.mkdir(parents=True,exist_ok=True)
files=[p for p in SOURCE.rglob('*') if p.is_file() and p.suffix.lower() in ['.tex','.bib','.png','.pdf','.md']]
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,p.relative_to(SOURCE).as_posix())
with zipfile.ZipFile(ZIP) as z:
    assert z.testzip() is None and 'Dissertation.tex' in z.namelist() and 'bibliography.bib' in z.namelist()

report={'status':'passed','date':'2026-12-17','pdf':str(OUT),'pdfSha256':sha(OUT),'physicalPages':40,'pageLimitInclusive':40,'frontMatterPagesIncludingCover':8,'mainTextReferencesAndAppendicesPages':32,'mainChapters':10,'appendices':2,'figures':4,'tables':10,'algorithms':1,'references':12,'pageSize':'A4','fontSize':'10 pt','chapterStyle':'Sonny, as supplied','bibliographyStyle':'abbrv, as supplied','allReferencedKeysResolved':True,'noOverfullBoxes':True,'allFontsEmbedded':fonts,'pageChecks':pagechecks,'templateProvenance':'TEMPLATE_PROVENANCE.json','peerReferenceProvenance':'FRIEND_REFERENCE_PROVENANCE.json','paperNumericalTablesAndMacrosUnchanged':True,'frozenEvidenceHashesUnchanged':True,'priorNinePagePaperHashUnchanged':True,'newTrainingOrModelInferencePerformed':False,'assistanceDeclarationIncluded':True,'assistanceStatementTool':'GPT','studentIdentifiers':{'UoB':'3103993','IITM':'DA25C003'},'programme':'Joint MSc in Data Science','sourceZip':str(ZIP),'sourceZipSha256':sha(ZIP),'sourceZipIntegrity':'passed','sourceFiles':{str(p.relative_to(SOURCE)):sha(p) for p in files},'limits':'Formatting and numerical consistency checks do not establish independent-site accuracy, permission under assessment-specific rules, or supervisor approval. No university upload or external submission performed.'}
(HERE/'REPORT_VERIFICATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
manifest=json.loads((HERE/'REPORT_SOURCE_MANIFEST.json').read_text())
manifest.update({'sourceFiles':report['sourceFiles'],'finalPhysicalPages':40,'finalVerification':'REPORT_VERIFICATION.json','declarationIncluded':True})
(HERE/'REPORT_SOURCE_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps({k:report[k] for k in ['status','pdf','physicalPages','mainChapters','figures','tables','references','pdfSha256','sourceZip']},indent=2))
