"""Dissertation addendum from measured extension results; preserves prior report."""
import json,html,re
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer,PageBreak,Image,KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent/'output/pdf';SUB=ROOT/'submission'
def read(p):return json.loads((ROOT/p).read_text())
f=read('runs/published_figure_v1/results.json');c=read('runs/coverage_extension_v1/results.json');m=read('runs/microscopy_rr2/results.json');s=read('runs/coverage_stability_v1/results.json');a=read('runs/coverage_stability_v1/reportability.json')
names={'unet_resnet34':'U-Net / ResNet34, raw','segformer_b0':'SegFormer-B0, raw','upernet_convnextv2_atto':'UPerNet / ConvNeXt V2, raw','upernet_mobilenetv4':'UPerNet / MobileNetV4, raw','deployed_balanced':'Deployed Balanced, forced rule','deployed_sensitive':'Deployed Sensitive, forced rule'}
pages=[]
def p(s):return('p',s)
def h(s):return('h',s)
def t(headers,rows,widths):return('table',(headers,rows,widths))
def fig(file,caption,height):return('fig',(file,caption,height))
def page(title,*blocks):pages.append((title,blocks))
page('Validating Solar-Panel Soiling Coverage Without New Manual Annotation',
 p('Arkaprava Ghosh | Walmart Center for Tech Excellence (WCTE)<br/>Master\'s project - validation addendum | 11 December 2026'),
 h('Question and completed extension'),
 p('The project estimates stain pixels and their percentage in a photograph or a perspective-rectified panel region. This extension asks how that percentage can be checked without asking the student to draw new masks. It combines existing published references, a controlled image-generation study and automatic sensitivity diagnostics. Their evidence scopes are kept separate.'),
 t(['Evidence','Completed work','What it establishes'],[
 ['Real-panel figure references','Seven existing photo/mask pairs extracted automatically from an open-access paper; six frozen systems scored.','A limited approximate real-panel comparison. Author selection, correlation and rasterisation prevent a representative field-accuracy claim.'],
 ['Controlled RGB photographs','816 composites: 544 train, 136 validation, 136 test; exactly counted digital support on 48 public photographs.','Rendered-support error under weak clean-background assumptions; not natural-soiling accuracy.'],
 ['Independent real-glass measurements','Eight dark-field micrographs and published expert area tables retrieved and checksummed.','Agreement of a separate fixed particle-thresholding method with uncertain expert measurements; not RGB U-Net validation.'],
 ['Per-upload reliability checks','Four orientations tested; moving masks, changing area and screening disagreement flagged.','Sensitivity to known transformations, not a calibrated confidence interval.'],
 ],[106,180,182]),
 p('The newly trained pixel component did not pass its preregistered validation guards and was rejected. Neural checkpoints and the screening head are unchanged. The interface now withholds a percentage when screening suppresses a substantial raw stain mask, instead of displaying the disputed result as 0%. The earlier 9 December report and submission archive are preserved.'),
 p('<b>Conclusion:</b> the project now has a limited real-panel reference comparison, a reproducible coverage stress test and clearer refusal behaviour. Broad stain-area accuracy on arbitrary real photographs remains unestablished. No new user-drawn annotation was created.'),
)
page('1. Existing real-panel references: method and results',
 p('Go et al. [1] publish Figure 16 with real solar-panel photographs in row (a) and existing ground-truth masks in row (b). The original figure was downloaded under the article\'s CC BY 4.0 terms. A deterministic layout extractor detects six content bands and seven image columns. Only the first two bands are used as input/reference pairs; author model outputs in rows (c)-(f) are never used as truth.'),
 p('Detected cells are approximately 336-338 pixels wide, with photo and mask bands of different heights. Masks are aligned to the photo using nearest-neighbour resizing. Foreground is the displayed mask at grayscale >=128. Reference sensitivity is also recorded for cutoffs 64/128/192 and border trims 0/1/2 pixels. These ranges describe figure-reproduction sensitivity, not statistical confidence.'),
 t(['Frozen system','N','Approx. Dice','MAE (pp)','Bias (pp)'],[[names[k],v['n'],f'{v["meanDice"]:.3f}',f'{v["coverageMAE_PP"]:.2f}',f'{v["signedBiasPP"]:.2f}']for k,v in f['results'].items()],[185,27,79,84,93]),
 fig('published-real-panel-results.png','Figure 1. Existing raster-reference comparison. The intervals show sensitivity to reference extraction, not confidence limits. All six model settings were fixed before this diagnostic.',165),
 p('Exact decoded and close perceptual checks found no matches against 84 source candidates and 1,695 included publisher photographs (1,779 comparisons per extracted pair). This does not prove unseen-site independence. The seven author-selected examples can be correlated and are not a random field sample. They are not the paper\'s full 100-image external test set.'),
 p('SegFormer and ConvNeXt show lower descriptive area errors here. Their difference is small relative to reference sensitivity, so no winner or statistical superiority is claimed. No model, cutoff or calibration is selected using these seven outcomes. The original validation-selected deployment is retained.'),
)
page('2. Inspecting the published examples',
 fig('published-pairs.png','Figure 2. Published photographs, existing raster references and frozen Balanced outputs. Rows are selected by low, median and high reference coverage, not by prediction success. Source photographs/reference masks: Go et al. [1], Figure 16, CC BY 4.0. Model overlays are computed in this project.',365),
 p('The low-reference example, figure16-06, has an approximate published reference of 36.63%. Its raw U-Net mask covers 26.61%, but image screening suppresses it to a forced-rule count of 0%. This identifies a concrete failure of treating a predicted clean image as a verified zero-soiling measurement.'),
 p('The updated interface withholds the percentage for this disagreement and offers the raw mask for inspection. It does not replace zero with the published reference or alter the model to fit the example. The other two rows show that the dense model can underestimate large translucent deposits even when screening accepts the image.'),
 p('Figure extraction is useful for a limited sanity check, but does not recover original camera pixels or exact native annotations. The broadest per-case reference sensitivity interval is approximately 14.57 percentage points. The image-fraction denominator also must not be described as independently calibrated physical glass area.'),
)
page('3. Controlled coverage and a rejected model update',
 p('A background-separated rendered-support dataset uses 32 publisher-clean training photographs, eight validation photographs and eight test photographs from the corresponding original publisher partitions. Exact/close duplicate filtering is applied before rendering. Each background supplies one clean case plus four target fractions (1%, 5%, 15%, 40%), two styles (diffuse or opaque spots) and two variants: 17 cases per background.'),
 p('There are 544 training, 136 validation and 136 test composites. Masks count digitally added support exactly. The photographed background is real, while the stain is rendered and the base-clean label is weak. This is not ground truth for naturally occurring dirt. Prior use of some publisher images for image-level evaluation is disclosed.'),
 p('A histogram gradient-boosted pixel component was fitted on 522,097 sampled training pixels using 23 colour/texture features, existing author masks and rendered training masks. No validation/test pixel is fitted. Twenty-five blend/threshold candidates are evaluated using validation only. Activation requires at least a 20% controlled-MAE improvement, source Dice within 0.02 of the baseline, source MAE within 0.25 pp, and publisher validation balanced accuracy within 0.01.'),
 fig('controlled-coverage-results.png','Figure 3. Validation tradeoff and controlled-test predictions. Lower rendered-data error alone is insufficient to activate a component that damages the source-mask guard.',175),
 t(['Measure','Observed outcome'],[
 ['Previous Balanced: controlled validation MAE',f'{c["baselineValidation"]["controlled"]["coverageMAE_PP"]:.2f} pp'],
 ['Lowest candidate controlled validation MAE','14.77 pp, but source validation Dice fell to 0.600; candidate ineligible.'],
 ['Selection','No candidate passed all guards; previous model retained.'],
 ['Retained model: controlled test MAE',f'{c["results"]["selected"]["controlledTest"]["coverageMAE_PP"]:.2f} pp on 136 composites.'],
 ],[224,244]),
 p('The stress test reveals a substantial transfer gap despite the earlier low source-domain area error. This negative result is retained. There is no claimed improvement in natural-stain percentage accuracy from this training trial.'),
)
page('4. Independent real-glass area measurements',
 p('The RR2 study [2] provides eight dark-field micrographs of naturally soiled solar glass from eight locations, plus existing expert particle-area measurements. Forty-eight selected original files were retrieved from the repository\'s official public ZIP, verified against published SHA-256 values, and retained without modifying their source tables. Each micrograph is 1,388 x 1,040 pixels.'),
 p('The reference is the median of the ten manual-threshold operator rows actually present for each image. The CSV variable f is a fractional area: reported percent = 100 x f. Operator minimum, maximum, count and interquartile range are retained. The publication discusses eleven operators overall, but the available manual tables contain ten rows per image. Missing observations are not silently filled.'),
 fig('real-glass-measurements.png','Figure 4. Expert median and full observed operator range versus fixed automatic methods. The range is inter-operator disagreement, not a confidence interval or exact pixel ground truth.',196),
 t(['Fixed method','N','MAE vs median (pp)','Signed bias (pp)','Inside expert range'],[[k,v['n'],f'{v["coverageMAE_PP"]:.2f}',f'{v["signedBiasPP"]:.2f}',str(v['withinOperatorRange'])+'/8']for k,v in m['summary'].items()],[86,27,135,112,108]),
 p('Otsu was declared as the primary method before these scores were computed; Triangle and IsoData are secondary comparisons. No method or fitted threshold is selected using all eight outcomes. Otsu underestimates all eight expert medians. Fine particles and differing threshold definitions make area measurement method-dependent; a simple automatic mask cannot be assumed to be independent truth.'),
 p('These are real solar-glass images with published area measurements, but microscope optics and particle scale differ greatly from ordinary panel/drone photographs. This experiment validates a separate measurement comparison and its units. It does not validate the RGB U-Net, and no Dice score is claimed without corresponding independent pixel masks.'),
)
page('5. Orientation checks and disputed-zero refusal',
 p('Every new website assessment applies the complete deployed model to the same assessed region in four orientations: identity, horizontal flip, vertical flip and 180-degree rotation. Masks are mapped back before comparing locations. The primary estimate remains the identity result. The app records the percentage range, spread and overlap; it flags spread above 5 pp, changed screening decisions, substantial-mask IoU below 0.5, or dense/screening disagreement.'),
 fig('orientation-stability.png','Figure 5. Existing source references and orientation ranges, plus a real-photo diagnostic. A narrow transformation range is not a calibrated error bar; only 3 of 21 source references lie inside it.',175),
 t(['Diagnostic cohort','Observed result'],[
 ['21 source test cases','Two flagged; mean orientation spread 1.19 pp. Reference inside the orientation range: 3/21. This is descriptive containment, not nominal statistical coverage.'],
 ['32 publisher class-test photographs','16 clean and 16 dirty, selected by fixed seeds. 25 flagged; mean spread 15.96 pp. One of the seven stable cases still has a wrong image class. No true area masks are available.'],
 ['Disputed-zero reporting policy','If screening suppresses a raw dense mask >=0.5%, withhold the percentage and issue no cleaning-threshold decision.'],
 ],[155,313]),
 p('This refusal policy was added after the published-figure diagnostic exposed a false zero. It is a documented operational fix, not a newly independent validation of selective prediction. It withholds one of the seven published examples. In the 32-photo class diagnostic it would withhold 18 cases, including 14 labelled clean and four labelled dirty. This improves the honesty of the output at a cost in availability; it does not establish that remaining percentages are correct.'),
 p('The API exports coverageReportable, reportableCoveragePct and reportingPolicyVersion. On disagreement, reportableCoveragePct and the threshold decision are null. The legacy coveragePct remains the forced-rule mask count for historical scoring and must not be used as a reportable measurement without the flag. Old saved disagreements are also displayed as withheld.'),
)
page('6. Reproduction, verification and next research',
 h('Reproduce without new annotation'),
 p('Install the pinned project environment and use the supplied acquisition/preparation scripts. acquire_coverage_references.py retrieves the public RR2 data; microscopy_coverage.py runs the fixed measurement comparison. acquire_published_figure.py verifies the published figure; published_figure_validation.py extracts pairs, audits overlap and scores the six frozen systems. prepare_controlled_coverage.py freezes or restores the controlled composites; train_coverage_extension.py performs the guarded training trial. audit_coverage_stability.py records the diagnostic results. Completed-run guards preserve previous outputs.'),
 p('The new live API tests pass for published references, exact mask counting, automatic stability, skipping diagnostics without changing the primary estimate, saved-reference restoration and the known false-zero refusal. Seven new unit tests verify renderer area, threshold arithmetic, transformation behaviour, source units, file checksums, separated backgrounds and published-mask geometry. The earlier protocol/geometry, JavaScript, smoke and idle-connection checks are retained. Six original neural/screening artifacts were checked against the 9 December package and remain unchanged.'),
 h('Dissertation interpretation'),
 p('The original source benchmark, the seven-example publication diagnostic, rendered support, real-glass microscopy and image-class tests are different evidence layers. Report their sample sizes, denominators, source dependence and reference uncertainty separately. The new area results do not establish cleaning economics, energy loss, dust mass or calibrated square metres. No guaranteed field accuracy or publication acceptance is claimed.'),
 h('Strongest next step'),
 p('Obtain a larger original-camera real-panel test release with existing independent masks, preferably the authors\' complete real-panel test set or another independently annotated collection. The seven published cases now form a developmental diagnostic and should not be repeatedly presented as a pristine final holdout. SegFormer and ConvNeXt are sensible candidates for that next comparison, with all model selection completed on separate validation data.'),
 p('If existing public raw masks remain unavailable, a future physical known-area experiment can avoid drawing polygons: photograph removable targets with measured area and fiducial registration, then derive reference area geometrically. It still requires physical image capture and validates those targets rather than all natural dust. Pseudo-labels, Grad-CAM, box masks, orientation agreement and power-loss labels alone cannot supply independent natural-stain area truth.'),
)
page('7. Sources and evidence',
 p('[1] Go et al. Unified Generative Data Augmentation for Efficient Solar Panel Soiling Localization. Electronics 13(24), 4859 (2024), Figure 16 and Appendix A. https://doi.org/10.3390/electronics13244859 . Article CC BY 4.0; figure SHA-256 and extraction coordinates are in data/figure_reference_v1.'),
 p('[2] Smestad et al. Variability and associated uncertainty in image analysis for soiling characterization in solar energy systems. Original images, methods and tables: https://doi.org/10.17632/sss2jf7t9g.1 ; associated article https://doi.org/10.1016/j.solmat.2023.112437 . Dataset CC BY 4.0.'),
 p('[3] PVSDL public image-class corpus, pinned revision adb5be58b27d58f3631496df187817380b0b75de. https://huggingface.co/datasets/asdmd/PVSDL_DATASET . Individual-photo provenance remains unverified. All performance values in this addendum are computed by this project, not copied from the cited studies.'),
)

def build():
    for name,file in [('T','times.ttf'),('TB','timesbd.ttf'),('TI','timesi.ttf'),('TBI','timesbi.ttf')]:pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
    pdfmetrics.registerFontFamily('T',normal='T',bold='TB',italic='TI',boldItalic='TBI')
    body=ParagraphStyle('body',fontName='T',fontSize=11,leading=14.2,spaceAfter=8);title=ParagraphStyle('title',parent=body,fontName='TB',fontSize=24,leading=28,spaceAfter=18);heading=ParagraphStyle('heading',parent=title,fontSize=18,leading=22,spaceAfter=15);sub=ParagraphStyle('sub',parent=body,fontName='TB',fontSize=12,leading=15,spaceBefore=4,spaceAfter=7);cell=ParagraphStyle('cell',parent=body,fontSize=9.2,leading=11.6,spaceAfter=0);caption=ParagraphStyle('caption',parent=body,fontSize=9,leading=11.5,spaceAfter=10)
    story=[];md=[]
    for i,(name,blocks)in enumerate(pages):
        if i:story.append(PageBreak())
        story.append(Paragraph(html.escape(name),title if i==0 else heading));md+=['# '+name,'']
        for kind,value in blocks:
            if kind=='p':story.append(Paragraph(value,body));md+=[re.sub('<[^>]+>','',value.replace('<br/>','\n\n')),'']
            elif kind=='h':story.append(Paragraph(html.escape(value),sub));md+=['## '+value,'']
            elif kind=='table':
                headers,rows,widths=value;data=[[Paragraph('<b>'+html.escape(str(x))+'</b>',cell)for x in headers]]+[[Paragraph(html.escape(str(x)),cell)for x in row]for row in rows];tab=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');tab.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf0e7')),('LINEBELOW',(0,0),(-1,-1),.25,colors.HexColor('#c4d1c4')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6)]));story+=[tab,Spacer(1,10)];md+=['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(str(x)for x in row)+' |'for row in rows]+['']
            elif kind=='fig':
                file,text,maxheight=value;path=SUB/'coverage-figures'/file;w,h=ImageReader(str(path)).getSize();scale=min(468/w,maxheight/h);story.append(KeepTogether([Image(str(path),width=w*scale,height=h*scale),Spacer(1,6),Paragraph(html.escape(text),caption)]));md+=['!['+text+'](coverage-figures/'+file+')','']
    def footer(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#c4d1c4'));canvas.line(72,51,540,51);canvas.setFont('T',8);canvas.setFillColor(colors.HexColor('#596b5a'));canvas.drawString(72,38,'Arkaprava Ghosh | SolarSight coverage-validation addendum | 11 December 2026');canvas.drawRightString(540,38,str(doc.page));canvas.restoreState()
    OUT.mkdir(parents=True,exist_ok=True);path=OUT/'SolarSight_Coverage_Validation_Addendum.pdf';SimpleDocTemplate(str(path),pagesize=(612,792),leftMargin=72,rightMargin=72,topMargin=59,bottomMargin=65,title=pages[0][0],author='Arkaprava Ghosh').build(story,onFirstPage=footer,onLaterPages=footer);(SUB/'COVERAGE_VALIDATION_ADDENDUM.md').write_text('\n'.join(md),encoding='utf-8');print('Coverage addendum:',len(PdfReader(str(path)).pages),'pages; planned:',len(pages))
if __name__=='__main__':build()
