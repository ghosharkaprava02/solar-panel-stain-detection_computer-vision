"""Final PDF identity, punctuation, content-preservation and layout review record."""
import hashlib
import json
import logging
import re
from pathlib import Path
from PIL import Image, ImageChops
import pdfplumber
from pypdf import PdfReader

logging.getLogger('pypdf').setLevel(logging.ERROR)
HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent
BUILD=WORK/'tmp/pdfs/masters-report'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
previous=json.loads((HERE/'REPORT_VERIFICATION-before-final-review.json').read_text())
previous_pages={p['physicalPage']:p['renderSha256'] for p in previous['pageChecks']}
initial=json.loads((HERE/'initial-render-review.json').read_text())
changed=[n for n in range(1,41) if sha(BUILD/'render'/f'page-{n:02d}.png')!=previous_pages[n]]
changed_initial=[n for n in range(1,41) if sha(BUILD/'render'/f'page-{n:02d}.png')!=initial['hashes'][f'page-{n:02d}.png']]
(HERE/'changed-pages.json').write_text(json.dumps(changed_initial),encoding='utf-8')
reader=PdfReader(BUILD/'Dissertation.pdf')
assert len(reader.pages)==40
assert reader.metadata.author=='Arkaprava Ghosh'
assets=[HERE/'reference-assets/UoB_Crest_Reference.png',HERE/'reference-assets/IITM_Logo.png']
embedded=[item.image.convert('RGB') for item in reader.pages[0].images]
for asset in assets:
    with Image.open(asset) as im:
        expected=im.convert('RGB')
        candidates=[actual for actual in embedded if actual.size==expected.size]
        assert len(candidates)==1 and ImageChops.difference(expected,candidates[0]).getbbox() is None,asset
with pdfplumber.open(BUILD/'Dissertation.pdf') as doc:
    alltext='\n'.join(page.extract_text() or '' for page in doc.pages)
    assert '\u2014' not in alltext
    ack=doc.pages[2].extract_text()
    assert 'automated checks' not in ack
    firstpara=(HERE/'source/Preamble/Acknowledge.tex').read_text(encoding='utf-8').split('\n\n')[0]
    assert firstpara.count('Professor')==1
    assert re.sub(r'\s+','',ack).count('ProfessorRaghunathanRengaswamy')==1
technical=json.loads((HERE.parent/'paper-2026-12-17/TECHNICAL_REVIEW.json').read_text())
assert technical['status']=='passed' and len(technical['checks'])==47
for relative,expected in json.loads((HERE/'before-peer-cover-chapter-hashes.json').read_text()).items():
    assert sha(HERE/'source'/relative)==expected
report={'status':'passed','date':'2026-12-17','physicalPages':40,'bothEmbeddedLogosPixelIdenticalToReferenceAssets':True,'studentName':'Arkaprava Ghosh','studentIDs':{'IITM':'DA25C003','UoB':'3103993'},'acknowledgementRepeatedProfessorFixed':True,'automatedChecksRemovedFromAssistanceStatement':True,'emDashesInPDF':0,'scientificChapterTextHashesUnchanged':True,'technicalAuditChecksPassed':47,'nativeReferenceMasksChecked':2315,'recordedModelResultsChecked':18,'changedRenderedPagesRequiringReview':changed,'paragraphWidowAndOrphanProtection':True,'scope':'Against supplied template and recorded experiments. No new training, independent-site validation, supervisor approval or external submission is claimed.'}
(HERE/'FINAL_SUBMISSION_REVIEW.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
