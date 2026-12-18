"""Build the supplied report template from the audited paper and frozen evidence."""
import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAPER = ROOT/'paper-2026-12-17'
OUT = HERE/'source'
# Freeze the approved report text independently of later paper-only availability edits.
PAPER_SOURCE = HERE/'paper-source-frozen.tex'
article = PAPER_SOURCE.read_text(encoding='utf-8')

def write(relative, text):
    p=OUT/relative
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text.strip()+'\n',encoding='utf-8')

def section(name, starred=False):
    marker = '\\section'+('*' if starred else '')+'{'+name+'}'
    start=article.index(marker)+len(marker)
    rest=article[start:]
    end=re.search(r'\n\\(?:section\*?\{|begin\{thebibliography)',rest)
    return rest[:end.start()] if end else rest

def body(text):
    text=text.replace('\\begin{samepage}','').replace('\\end{samepage}','')
    text=text.replace('\\subsection{','\\section{')
    text=text.replace('{table*}','{table}').replace('{figure*}','{figure}')
    text=re.sub(r'\\Description\{[^\n]*\}\n?', '',text)
    text=re.sub(r'\\input\{(tables/[^}]+)\}',r'\\fitTable{\1}',text)
    return text.strip()

OUT.mkdir(exist_ok=True)
for name in ['BirmCrest.png','BirmLogo.png']:
    (OUT/'Preamble').mkdir(exist_ok=True)
    shutil.copy2(HERE/'template-original/Preamble'/name,OUT/'Preamble'/name)
for name in ['UoB_Crest_Reference.png','IITM_Logo.png']:
    shutil.copy2(HERE/'reference-assets'/name,OUT/'Preamble'/name)
for folder in ['tables','images']:
    (OUT/folder).mkdir(exist_ok=True)
    for p in (PAPER/folder).iterdir():
        if p.is_file():shutil.copy2(p,OUT/folder/p.name)
shutil.copy2(PAPER/'numbers.tex',OUT/'numbers.tex')

write('Dissertation.tex',r'''
\documentclass[10pt,a4paper,oneside]{report}
% Original template typography and chapter style retained. Graphics driver is automatic.
\usepackage{amsmath}
\usepackage{algorithm}
\usepackage{algorithmic}
\usepackage{fancyhdr}
\usepackage{graphicx}
\usepackage{multirow}
\usepackage{setspace}
\usepackage{verbatim}
\usepackage{booktabs}
\usepackage{eso-pic}
\usepackage[Sonny]{fncychap}
\usepackage{fontspec}
\setmainfont{lmroman10-regular.otf}[BoldFont=lmroman10-bold.otf,ItalicFont=lmroman10-italic.otf,BoldItalicFont=lmroman10-bolditalic.otf]
\usepackage[hidelinks,bookmarksnumbered]{hyperref}
% Compact front-matter headings: retain Sonny rules without its extra 50/80 pt gaps.
\newif\ifreportfrontmatter
\reportfrontmattertrue
\makeatletter
\let\reportoriginalstarredheading\@makeschapterhead
\renewcommand{\@makeschapterhead}[1]{%
  \ifreportfrontmatter
    \vspace*{0pt}%
    {\parindent\z@\normalfont\interlinepenalty\@M
     \CTV\raggedleft\mghrulefill{\RW}\par\nobreak
     \vskip 5\p@\CTV\FmTi{#1}\par\nobreak
     \mghrulefill{\RW}\par\nobreak\vskip 24\p@}%
  \else\reportoriginalstarredheading{#1}\fi}
\makeatother
\input{numbers}
\setlength{\emergencystretch}{3em}
\widowpenalty=10000
\clubpenalty=10000
\displaywidowpenalty=10000
\setlength{\headheight}{14pt}
\fancyhf{}
\pagestyle{fancy}
\renewcommand{\headrulewidth}{0.2pt}
\cfoot{\thepage}
\newsavebox{\reporttable}
\newcommand{\fitTable}[1]{\sbox{\reporttable}{\input{#1}}\ifdim\wd\reporttable>\linewidth\resizebox{\linewidth}{!}{\usebox{\reporttable}}\else\usebox{\reporttable}\fi}
\setcounter{topnumber}{3}
\setcounter{totalnumber}{5}
\renewcommand{\topfraction}{0.9}
\renewcommand{\textfraction}{0.08}
\hypersetup{pdftitle={Soiling and Obstruction Coverage on Solar Panels: An Evaluation of Segmentation Models},pdfauthor={Arkaprava Ghosh}}
\begin{document}
\hypersetup{pageanchor=false}
\include{Preamble/Frontpage}
\pagenumbering{roman}
\hypersetup{pageanchor=true}
\include{Preamble/Abstract}
\include{Preamble/Acknowledge}
\include{Preamble/Abbreviations}
\include{Preamble/Contents}
\include{Preamble/Lists}
\include{Preamble/ChapterMods}
\include{Chapter1/Chapter1}
\include{Chapter2/Chapter2}
\include{Chapter3/Chapter3}
\include{Chapter4/Chapter4}
\include{Chapter5/Chapter5}
\include{Chapter6/Chapter6}
\include{Chapter7/Chapter7}
\include{Chapter8/Chapter8}
\include{Chapter9/Chapter9}
\include{Chapter10/Chapter10}
\clearpage
\phantomsection\addcontentsline{toc}{chapter}{Bibliography}
\fancyhead[R]{\small Bibliography}
\bibliographystyle{abbrv}
\bibliography{bibliography}
\include{Appendices/Appendices}
\end{document}
''')
write('Preamble/Frontpage.tex',r'''
\begin{titlepage}
\thispagestyle{empty}
% Logo positions and dimensions reproduce the supplied reference in PDF points.
\AddToShipoutPictureBG*{\AtPageLowerLeft{%
\setlength{\unitlength}{1bp}%
\put(150.331,672.520){\includegraphics[width=66.210437bp,height=79.371533bp]{Preamble/UoB_Crest_Reference.png}}%
\put(372.156,672.520){\includegraphics[width=79.368bp,height=79.368bp]{Preamble/IITM_Logo.png}}%
\put(297.638,590.46){\makebox(0,0){\parbox{470bp}{\centering\fontsize{17.28}{18}\selectfont\bfseries
Soiling and Obstruction Coverage\\
on Solar Panels: An Evaluation\\
of Segmentation Models}}}%
\put(297.638,527.02){\makebox(0,0){\parbox{470bp}{\centering\fontsize{12}{18}\selectfont
Dissertation submitted for the\\Joint MSc in Data Science}}}%
\put(297.638,441.24){\makebox(0,0){\parbox{470bp}{\centering\fontsize{14.4}{18}\selectfont\bfseries Arkaprava Ghosh}}}%
\put(297.638,416.29){\makebox(0,0){\parbox{470bp}{\centering\fontsize{10}{14}\selectfont
UoB Student ID: 3103993\quad\textbar\quad IITM Roll No.: DA25C003}}}%
\put(297.638,378.90){\makebox(0,0){\parbox{470bp}{\centering\fontsize{9.2}{14}\selectfont
\textbf{Primary supervisor:} Professor Raghunathan Rengaswamy (IIT Madras)\\
\textbf{Secondary supervisor:} Dr Jian Liu (University of Birmingham)}}}%
\put(183.436,306.18){\makebox(0,0){\parbox{220bp}{\centering\fontsize{10}{18}\selectfont
\textbf{School of Computer Science}\\
College of Engineering and Physical\\Sciences\\University of Birmingham}}}%
\put(411.840,324.12){\makebox(0,0){\parbox{220bp}{\centering\fontsize{10}{18}\selectfont
\textbf{Department of Data Science and AI}\\Indian Institute of Technology Madras}}}%
\put(297.638,240.31){\makebox(0,0){\parbox{470bp}{\centering\fontsize{12}{18}\selectfont December 2026}}}%
}}
\null
\end{titlepage}
''')
abstract=article.split('\\begin{abstract}',1)[1].split('\\end{abstract}',1)[0].replace('This paper evaluates','This report evaluates')
write('Preamble/Abstract.tex',r'\chapter*{Abstract}\addcontentsline{toc}{chapter}{Abstract}'+'\n'+abstract)
ack=r'''
I am grateful to my primary guide, Professor \mbox{Raghunathan Rengaswamy}, who heads the Walmart Center for Tech Excellence (WCTE) and is a faculty member in the Department of Data Science and AI at IIT Madras. Despite his hectic schedule, he always made time to guide me and help me work through the project. I am thankful for his patience, encouragement and the opportunity to work at WCTE.

I thank Mr \mbox{Ramesh Murugan Natarajan}, Chief Technology Officer at WCTE, and Dr \mbox{Kavitha Muniswamy}, Project Manager at WCTE, for their guidance and support during the project. Their encouragement helped me approach the work with greater clarity.

I am also grateful to Dr~Jian~Liu, Associate Professor in the School of Computer Science at the University of Birmingham, and my secondary guide. I appreciate the time he took to review my final project and provide guidance from the United Kingdom while I carried out the work in India.

I acknowledge the researchers who made the datasets and annotations used in this study publicly available.

I am also grateful to the friends I met at IIT Madras: Viraj, Abhishek, Kashif, Puneet, Shivam, \mbox{Venkata Prakash} and Devashish. Each of them taught me a great deal, and their friendship made even the busiest days feel lighter. I will always treasure the conversations, encouragement and memories we shared.

Finally, I thank my mother for her constant encouragement and support throughout this project. Her patience and belief in me have meant a great deal.
'''.strip()
write('Preamble/Acknowledge.tex',r'\chapter*{Acknowledgements}\addcontentsline{toc}{chapter}{Acknowledgements}'+'\n'+ack+r'''

\section*{Honour Code}
\addcontentsline{toc}{section}{Honour Code}
I certify that this dissertation presents my own project work, with third-party sources and generative AI assistance acknowledged. I defined the project objectives and practical requirements. \href{https://chatgpt.com/}{GPT} assisted with code development and debugging, and with data-preparation and evaluation scripts. Public datasets, existing annotations and third-party software are credited in the report. I take responsibility for the submitted work and the interpretation of its results.
''')
write('Preamble/Abbreviations.tex',r'''
\chapter*{Abbreviations and Notation}
\addcontentsline{toc}{chapter}{Abbreviations and Notation}
\begin{tabular}{ll}
AI & Artificial intelligence\\
BCE & Binary cross-entropy\\
CG & Equal-category, then equal-group weighting\\
CNN & Convolutional neural network\\
F & Equal-frame weighting\\
IoU & Intersection over union\\
MAE & Mean absolute error\\
MLP & Multilayer perceptron\\
pp & Percentage points\\
PV & Photovoltaic\\
ROI & Region of interest\\
UAV & Unmanned aerial vehicle\\
\end{tabular}
\vspace{6mm}

\begin{tabular}{ll}
$\Omega_i$ & Assessed pixel region for image $i$\\
$N_i$ & Number of assessed pixels\\
$p_{ij}$ & Predicted stain probability at pixel $j$\\
$y_{ij},\hat y_{ij}$ & Reference and predicted binary labels\\
$t$ & Validation-selected probability threshold\\
$C_i,\hat C_i$ & Reference and predicted coverage (\%)\\
$e_i$ & Signed coverage error (pp)\\
$D_i,J_i$ & Foreground Dice and IoU\\
$G_c,n_{cg}$ & Groups in category $c$; frames in group $g$\\
\end{tabular}
''')
write('Preamble/Contents.tex',r'\tableofcontents')
write('Preamble/Lists.tex',r'''
\phantomsection\addcontentsline{toc}{chapter}{List of Figures}
\listoffigures
\clearpage
\phantomsection\addcontentsline{toc}{chapter}{List of Tables}
\listoftables
''')
write('Preamble/ChapterMods.tex',r'''
\reportfrontmatterfalse
\pagenumbering{arabic}
\renewcommand{\chaptermark}[1]{\markboth{#1}{}}
\rhead{\small\thechapter.\ \leftmark}
\cfoot{\thepage}
''')

intro=body(section('Introduction'))
write('Chapter1/Chapter1.tex',r'\chapter{Introduction}'+'\n'+intro+r'''

\section{Objectives and deliverables}
The practical objective is to turn an assessed panel photograph into an inspectable binary mask and a percentage with an explicit denominator. The research objective is to test which implemented systems support that measurement under a documented split and selection procedure. These objectives require different evidence. A usable interface demonstrates that the pipeline runs; agreement with existing reference masks measures its performance on those references.

The completed deliverables are a source-domain model comparison, two existing-mask real-camera studies, a target-domain loss comparison, and a browser inspection tool. Data acquisition, label conversion, split auditing and reporting are scripted. Existing annotations are reused; no new stain boundaries were drawn by the student. Optional corner selection defines geometry, rather than supplying foreground labels.

\section{Scope of the report}
The term stain is used in the interface for the binary positive region. The UAV experiment also includes leaves, branches and paper, so the report uses the broader phrase soiling and obstruction. The measured percentage describes the specified visible region. It does not identify deposit mass, material thickness, electrical loss or the optimal cleaning time.

Chapters 2--5 establish the background, data, methods and evaluation rules. Chapter 6 presents the recorded findings, including failures and individual errors. Chapters 7--8 describe the application and verification. Chapters 9--10 discuss the limits and distinguish completed work from proposed extensions. The appendices give a worked metric example and an evidence ledger.
''')

related=body(section('Related Work'))
write('Chapter2/Chapter2.tex',r'\chapter{Background and Related Work}'+r'''
\section{From image classification to area measurement}
An image classifier returns a label or score for the whole photograph. Object detection usually returns a box enclosing an object. Neither representation directly specifies which panel pixels contain a deposit. A box can include clean cells between several small patches, and a dirty label contains no area information. Semantic segmentation instead assigns a foreground probability at each pixel, making a count-based estimate possible after thresholding.

This distinction also determines the required supervision. Image-level clean/dirty labels can train or assess screening, but cannot establish a segmentation mask's boundaries or coverage error. Public pixel masks permit those checks without creating new student annotations. Their usefulness still depends on label definitions, image provenance and the region over which the percentage is calculated.

\section{Datasets and segmentation systems}
'''+related+r'''

\section{Why coverage and overlap are separate targets}
A mask can predict the correct number of positive pixels in the wrong place. Conversely, a boundary error around a small deposit may produce a moderate Dice score while changing the total image fraction only slightly. Coverage error answers how far the percentage is from the supplied reference fraction. Dice and IoU answer how well the positive regions coincide. Neither metric alone establishes a reliable measurement.

The model comparison consequently uses both. It also separates source-domain learning from adaptation to a different release. Good agreement on generated variants or a fixed camera does not by itself demonstrate performance on UAV photographs. The report evaluates transfer on matched target crops rather than interpreting source scores as field accuracy.
''')

data=body(section('Data and Assessment Regions'))
write('Chapter3/Chapter3.tex',r'\chapter{Data Sources and Preparation}'+ '\n'+data+r'''

\section{Data roles and provenance}
The data serve distinct purposes. Translucent supplies the source-family pilot and earlier source checkpoints. De-Solar supplies the main UAV coverage benchmark. SoilingNet supplies original controlled-camera masks for a separate study and auxiliary fitting. PVSDL supplies image classes for screening and a validation safeguard. The experiments do not pool these different supervision types into one claim of pixel accuracy.

\begin{table}[htbp]
\centering\small
\caption{Data roles in the completed study. Counts refer to the processed cohorts described in this chapter, not independent sites.}
\begin{tabular}{p{24mm}p{30mm}p{51mm}}
\toprule Source & Supervision & Role\\\midrule
Translucent & Supplied support masks & Source pilot; 1,029/14/21 pairs\\
De-Solar & Panel/obstruction masks & UAV study; 1,180/323/628 crops\\
SoilingNet & Eight-class original masks & Separate 121/36/27 study; training-only auxiliary pairs\\
PVSDL & Clean/dirty image classes & Earlier screen; 1,186/254/255 images\\
\bottomrule
\end{tabular}
\end{table}

Every experimental row must be interpreted with its own geometry and split. In particular, 42,840 generated pairs do not imply 42,840 independent source appearances, and 628 UAV crops do not imply 628 installations. A publicly accessible release is also not automatically licensed for unrestricted redistribution. Source links, pinned acquisition records and restoration scripts are retained; this report does not grant rights to the underlying corpora.
''')

method=body(section('Method'))
write('Chapter4/Chapter4.tex',r'\chapter{Segmentation Models and Training}'+'\n'+method+r'''

\section{Training and inference have different roles}
Training uses the supplied binary mask to adjust model parameters. BCE penalises incorrect probabilities, Dice encourages foreground overlap, and the additional area term penalises disagreement between soft fractions. The training label is available during fitting; it is not an input to the neural model at inference. At assessment time the model receives RGB pixels. A reference mask, where one exists, is used for scoring and display, not to fill in missed model pixels.

The UAV benchmark does use reference validity geometry to define a fully assessed crop before inference. That assistance must be disclosed separately from foreground prediction. The experiment measures a segmenter on those derived crops; it does not assess an autonomous system for finding every panel in an unrestricted aerial scene.

\begin{algorithm}[htbp]
\caption{Frozen crop assessment after validation selection}
\begin{algorithmic}[1]
\REQUIRE RGB image, assessed geometry, frozen model, input size and threshold $t$
\STATE Select the whole image, supplied crop or rectified four-corner region.
\STATE Resize RGB to the recorded input grid and apply recorded normalisation.
\STATE Compute foreground logits and apply the sigmoid.
\STATE Resize probabilities to the assessed native grid.
\STATE Threshold at $t$ to obtain a raw binary mask.
\STATE Apply screening where used; count final foreground pixels.
\STATE Return the mask, counts, percentage and reporting status.
\IF{an existing reference is supplied}
\STATE Compute area and overlap metrics on exactly the same assessed region.
\ENDIF
\end{algorithmic}
\end{algorithm}
''')

evaluation=body(section('Evaluation Protocol'))
write('Chapter5/Chapter5.tex',r'\chapter{Evaluation Design}'+'\n'+evaluation+r'''

\section{Three decision layers}
Pixel threshold, image screening and cleaning review are different decisions. The pixel threshold turns a foreground probability into a binary label. An image screen can suppress the earlier profile's entire mask. A cleaning-review threshold compares a reportable percentage with a configurable policy value. A screen score is not a reference area, and a cleaning flag is not a validated statement about power loss.

The reported UAV selection uses area error subject to a Dice floor, while source selection uses validation Dice. The chosen architecture can therefore differ between the two experiments without inconsistency. Test scores describe the frozen systems after these choices. Replacing the validation winner with the best observed test row would change the role of that test set.

\section{What the benchmark can establish}
The strongest supported comparison uses the same target crops and references for old and adapted pipelines. Its before/after change includes resolution, training, thresholds and screening. The objective comparison is narrower because corresponding target runs use the same data schedule, but one seed and different selected checkpoints still limit causal interpretation. No cross-site uncertainty or statistical architecture advantage is inferred from a release-level average.
''')

results=body(section('Results'))
write('Chapter6/Chapter6.tex',r'\chapter{Results and Error Analysis}'+'\n'+results)

inspection=body(section('Inspection Tool and Verification'))
verification=inspection[inspection.index('Verification covers'):]
inspection=inspection[:inspection.index('Verification covers')].strip()
write('Chapter7/Chapter7.tex',r'\chapter{Inspection Application}'+'\n'+inspection+r'''

\section{Inspection workflow}
The operator first chooses an uploaded image or a fixed held-out demonstration. The assessed region must then be understood: whole-image mode includes background, whereas four corners define one selected planar region. The selected profile supplies the frozen model and threshold. The interface presents the output mask and overlay so that a numerical estimate can be compared with its visible spatial support.

The saved JSON accompanies the displayed result. It records the assessed size, positive count, threshold, profile and model identity, geometry where used, and whether the percentage is reportable. A fixed held-out demonstration can also restore its existing author reference. Ordinary uploads have no reference, so the interface cannot announce their true error.

\section{Interpreting an inspection result}
A high percentage can motivate closer inspection, but it does not establish an economically justified cleaning action. A low value can also be wrong if deposits are faint or missed. The Dirt example demonstrates this directly: a stable orientation range still lies below the reference. Reviewing the overlay and measurement scope is therefore part of using the prototype, not a substitute for independent validation.

Optional corner selection is human geometry input. It avoids stain brushing and does not train the model on an upload. The study's promise of no new student labelling refers to foreground annotation for training and scoring, not to a claim that every real-world inspection can be performed without framing decisions or review.
''')

write('Chapter8/Chapter8.tex',r'\chapter{Verification and Reproducibility}'+ '\n'+verification+r'''

\section{Data and numerical checks}
The report reuses the retained scientific evidence rather than creating new model results. The pre-submission manuscript audit completed 47 checks. It read 2,315 included native binary masks from the UAV and SoilingNet cohorts, verified all 368 original SoilingNet image/label Git blobs, checked eight-class remapping and capture-date boundaries, and reconstructed the target validation choices from their histories. It checked the arithmetic in 18 recorded source, UAV and controlled-camera system/run results.

Coverage percentages were independently recomputed from saved positive-pixel and denominator counts. Frame-weighted means were kept separate from equal-category/equal-group means. The added range and error-tail descriptions also come from the frozen per-image results. These checks can find arithmetic or cohort inconsistencies. They cannot prove that every reference boundary is correct or that the target images represent a new deployment site.

\section{Reproduction stages}
\begin{enumerate}
\item Restore the attributed source files using the retained acquisition records and pinned revisions.
\item Check source checksums and use the saved preparation rules and manifests. Do not silently replace frozen partitions.
\item Use the recorded architecture, input size, objective and optimisation settings for a reproduction run.
\item Complete validation-based checkpoint and threshold selection before evaluating the held-out test.
\item Count native assessed pixels and apply the specified frame or category/group weighting.
\item Check deployment counts against batch evaluation and preserve failed promotion guards in the interface.
\end{enumerate}

The retained checkpoints allow evaluation without repeating the short CPU training runs. A fresh training reproduction is a separate exercise and may vary across software and numerical environments. The current records establish the implemented run, rather than bitwise reproducibility on every machine. No clean-machine dependency-install certification or new site experiment was performed while writing this report.

\section{Evidence availability}
'''+body(section('Reproducibility and Data Availability',True)))

discussion=body(section('Discussion'))
future3d=discussion[discussion.index('General 3D inspection'):]
discussion=discussion[:discussion.index('General 3D inspection')].strip()
write('Chapter9/Chapter9.tex',r'\chapter{Discussion and Limitations}'+'\n'+discussion+r'''

\section{Sources of measurement error}
The measurement has several stages. Reference uncertainty affects the target against which predictions are scored. Framing uncertainty affects the denominator and which edge deposits remain observable. Resizing can remove or alias small structures. Segmentation and thresholding affect the predicted support. Screening adds a separate image-level failure mode. These errors should not be attributed to the architecture alone.

The matched UAV benchmark controls the assessed region for each comparison, but does not validate automatic framing or real-world material provenance. Its reference range also ends below 20\% coverage. Consequently, the ability to display percentages up to 100\% is an arithmetic property of the interface, rather than empirical support for heavily covered panels. Testing high-coverage and naturally soiled cases requires suitable new references.

\section{Research interpretation}
The result supports target-specific adaptation under a transparent protocol. It also supports retaining negative findings: the area penalty is not uniformly useful, the initial validation winner is not the same as every descriptive test winner, and a specialised target model can fail the safeguards for an earlier domain. These findings are more defensible than claiming one model works best on any panel image.

The application is a research prototype for visible coverage assessment. Repeated seeds, stronger provenance and independent-site masks would make a more reliable basis for field claims. A decision study relating coverage to output loss, cleaning cost and material type would be needed before a maintenance policy could be validated.
''')

write('Chapter10/Chapter10.tex',r'\chapter{Conclusions and Future Work}'+'\n'+body(section('Conclusion'))+r'''

\section{Next validation experiments}
The first priority is an independent final evaluation cohort with verified panel or capture-session identities. Existing masks should be preferred where available; any newly obtained unlabelled photograph can demonstrate inference but cannot establish percentage error. Further model tuning should use new development data, with a separate final holdout kept outside those choices.

Repeated seeds would quantify training variability. A target-only versus auxiliary-data comparison would test the contribution of the mixed training set. A fixed-checkpoint or tightly controlled loss comparison would help separate area-objective effects from checkpoint selection. Higher-resolution experiments are useful only where native imagery contains additional detail. All of these are proposed work and were not completed in the reported study.

\section{Extension to general 3D surfaces}
'''+future3d+r'''

For a future mesh with observed faces $\mathcal V$, face area $A_t$ and estimated covered fraction $q_t$, the measured observed-surface fraction would be
\begin{equation}
C_{\rm observed}=100\frac{\sum_{t\in\mathcal V}A_t q_t}{\sum_{t\in\mathcal V}A_t}.
\end{equation}
Here, $q_t$ must represent the covered part of a face rather than marking an entire coarse triangle from a single positive pixel. Image-to-mesh registration, view visibility and overlap handling would be required. Uniform mesh scale cancels in a percentage, while physical square metres require calibrated scale. Unobserved surface area must be reported separately rather than assigned a clean label.

A future portal could display the registered mesh, observed-area coverage and local high/low coverage regions, with links back to the contributing images. RGB photographs alone do not guarantee a recoverable metric surface, and single-view planar homography does not solve general curved geometry. This extension is a research plan, not a result or working 3D feature in the submitted prototype.
''')

write('Appendices/Appendices.tex',r'''
\appendix
\chapter{Worked Metric Example}
This is an illustrative arithmetic example, not an experimental case. Suppose an assessed region contains 10,000 pixels. The reference marks 1,000 as positive, the model marks 1,200, and 800 pixels are shared.

\begin{table}[htbp]\centering
\caption{Illustrative confusion counts for the worked example.}
\begin{tabular}{lr}\toprule Quantity & Pixels\\\midrule
True positive & 800\\
False positive & 400\\
False negative & 200\\
True negative & 8,600\\\bottomrule
\end{tabular}
\end{table}

The reference fraction is 10\% and the predicted fraction is 12\%, giving a signed error of $+2$ pp and absolute error of 2 pp. Dice is $1,600/2,200=0.727$ and IoU is $800/1,400=0.571$. Pixel accuracy is 94\%, despite missed and extra deposit regions. This shows why high overall accuracy is not enough for sparse foreground measurement.

If the image contains background outside the intended panel, those extra pixels change the whole-image fraction. A comparison remains meaningful only when reference and prediction share the same assessed region. A ground-truth-assisted crop and an automatic panel detector should therefore not be reported as the same experimental condition.

\chapter{Protocol and Evidence Ledger}
\section{Recorded protocol summary}
\begin{table}[htbp]\centering\small
\caption{Concise reproduction settings. Full protocols retain additional selection and safeguard details.}
\begin{tabular}{p{31mm}p{36mm}p{36mm}}\toprule Setting & Source pilot & UAV adaptation\\\midrule
Architectures & Four configured systems & U-Net and SegFormer\\
Input grid & $128\times128$ & $192\times192$\\
Epochs / seed & 6 / 42 & 6 / 42\\
Batch size & 8; drop final incomplete batch & 8; group-balanced sampling\\
AdamW learning rate & $3\times10^{-4}$ & $10^{-4}$\\
Weight decay & $10^{-4}$ & $10^{-4}$\\
Encoder training & All six epochs & Two frozen, four trainable\\
Objective & Equal BCE and soft Dice & Standard; standard plus area L1\\
Selection & Validation Dice & Validation area MAE with overlap guard\\\bottomrule
\end{tabular}
\end{table}

\section{Retained records}
The following paths are relative to the study folder. They identify the evidence rather than implying a public deposit.
\begin{itemize}
\item \path{data/prepared_v2/manifest.json}: source families, dates and variants.
\item \path{data/desolar_v1/manifest.json}: crop geometry and approximate groups.
\item \path{runs/pilot_v2/comparison.json}: four-system source comparison.
\item \path{runs/desolar_v1/selection.json}: validation choices and global guards.
\item \path{runs/desolar_v1/results.json}: all seven matched UAV systems.
\item \path{runs/soilingnet_v1/results.json}: separate original-mask study.
\item \path{runs/desolar_v1/deployment-verification.json}: 628-crop count parity.
\item \path{submission/REAL_DATA_VERIFICATION.json}: retained application checks.
\item \path{paper-2026-12-17/TECHNICAL_REVIEW.json}: extended numerical audit.
\end{itemize}

\section{What is not established}
The records do not establish independent multi-site accuracy, a validated economic cleaning threshold, calibrated upload confidence intervals or a working general-3D measurement system. Archive access and acquisition scripts also do not grant unrestricted image redistribution rights. These distinctions remain part of interpreting and reproducing the project.
''')

bib=r'''
@misc{pvsdl, author={{asdmd}}, title={{PVSDL\_DATASET}}, year={n.d.}, howpublished={Hugging Face dataset}, note={Retrieved 17 December 2026}, url={https://huggingface.co/datasets/asdmd/PVSDL_DATASET}}
@article{duran, author={Esteban Duran and Minh Tran and Malachi Massey and Adrian Gracia and Taisei Hanyu and Anh Tran and Roy McCann and Haitao Liao and Jackson Cothren and Meredith Adkins and Chase Rainwater and Ying Huang and Alan Mantooth and Ngan Le}, title={{SolarFormer++}: Multi-scale Transformer for Solar {PV} Profiling and Obstruction Localization for Degradation Mitigation}, journal={IEEE Transactions on Industry Applications}, year={2025}, volume={61}, number={6}, pages={9575--9591}, doi={10.1109/TIA.2025.3574675}, note={Dataset: \url{https://github.com/UARK-AICV/SolarFormerPlusPlus}}}
@article{go, author={Seung-Eun Go and Jeong-Hun Kim and Tserenpurev Chuluunsaikhan and Woo-Seok Choi and Sang-Hyun Choi and Aziz Nasridinov}, title={Unified Generative Data Augmentation for Efficient Solar Panel Soiling Localization}, journal={Electronics}, year={2024}, volume={13}, number={24}, pages={4859}, doi={10.3390/electronics13244859}}
@misc{smp, author={Pavel Iakubovskii}, title={{Segmentation Models PyTorch}}, year={2019}, howpublished={Software; version 0.5.0 used}, url={https://github.com/qubvel-org/segmentation_models.pytorch}}
@inproceedings{adamw, author={Ilya Loshchilov and Frank Hutter}, title={Decoupled Weight Decay Regularization}, booktitle={International Conference on Learning Representations}, year={2019}, url={https://arxiv.org/abs/1711.05101}}
@inproceedings{mehta, author={Sachin Mehta and Amar P. Azad and Saneem A. Chemmengath and Vikas Raykar and Shivkumar Kalyanaraman}, title={{DeepSolarEye}: Power Loss Prediction and Weakly Supervised Soiling Localization via Fully Convolutional Networks for Solar Panels}, booktitle={IEEE Winter Conference on Applications of Computer Vision}, year={2018}, pages={333--342}, url={https://deep-solar-eye.github.io/}}
@inproceedings{mobilenet, author={Danfeng Qin and Chas Leichner and Manolis Delakis and Marco Fornoni and Shixin Luo and Fan Yang and Weijun Wang and Colby Banbury and Chengxi Ye and Berkin Akin and Vaibhav Aggarwal and Tenghui Zhu and Daniele Moro and Andrew Howard}, title={{MobileNetV4}: Universal Models for the Mobile Ecosystem}, booktitle={Computer Vision -- ECCV 2024}, year={2024}, publisher={Springer}, pages={78--96}, doi={10.1007/978-3-031-73661-2_5}}
@inproceedings{unet, author={Olaf Ronneberger and Philipp Fischer and Thomas Brox}, title={{U-Net}: Convolutional Networks for Biomedical Image Segmentation}, booktitle={Medical Image Computing and Computer-Assisted Intervention -- MICCAI 2015}, publisher={Springer}, year={2015}, pages={234--241}, doi={10.1007/978-3-319-24574-4_28}}
@misc{soilingnet, author={{ThomasGust}}, title={{SoilingNet}}, year={n.d.}, howpublished={Code and original segmentation annotations}, note={Retrieved 17 December 2026}, url={https://github.com/ThomasGust/SoilingNet}}
@inproceedings{convnext, author={Sanghyun Woo and Shoubhik Debnath and Ronghang Hu and Xinlei Chen and Zhuang Liu and In So Kweon and Saining Xie}, title={{ConvNeXt V2}: Co-designing and Scaling {ConvNets} with Masked Autoencoders}, booktitle={IEEE/CVF Conference on Computer Vision and Pattern Recognition}, year={2023}, pages={16133--16142}, url={https://arxiv.org/abs/2301.00808}}
@inproceedings{upernet, author={Tete Xiao and Yingcheng Liu and Bolei Zhou and Yuning Jiang and Jian Sun}, title={Unified Perceptual Parsing for Scene Understanding}, booktitle={European Conference on Computer Vision}, year={2018}, pages={418--434}, url={https://arxiv.org/abs/1807.10221}}
@inproceedings{segformer, author={Enze Xie and Wenhai Wang and Zhiding Yu and Anima Anandkumar and Jose M. Alvarez and Ping Luo}, title={{SegFormer}: Simple and Efficient Design for Semantic Segmentation with Transformers}, booktitle={Advances in Neural Information Processing Systems}, volume={34}, year={2021}, pages={12077--12090}, url={https://arxiv.org/abs/2105.15203}}
'''
# The original template requests abbrv; include direct source information because
# classic abbrv does not print url/doi fields by itself.
entries=[]
for entry in bib.strip().split('\n'):
    url=re.search(r'url=\{([^}]+)\}',entry)
    doi=re.search(r'doi=\{([^}]+)\}',entry)
    link=url.group(1) if url else 'https://doi.org/'+doi.group(1) if doi else None
    if link:
        note=re.search(r'note=\{',entry)
        if note:
            pos=note.end()
            entry=entry[:pos]+r'\url{'+link+r'}. '+entry[pos:]
        else:
            entry=entry[:-1]+', note={'+r'\url{'+link+'}}}'
    entries.append(entry)
write('bibliography.bib','\n'.join(entries))

# Put the inference algorithm beside software verification so it does not occupy
# a nearly empty float page at the end of the training chapter.
p4=OUT/'Chapter4/Chapter4.tex';s4=p4.read_text()
algorithm=re.search(r'\\begin\{algorithm\}.*?\\end\{algorithm\}',s4,re.S).group()
p4.write_text(s4.replace(algorithm,'').replace(r'\section{Model configurations and comparison scope}',r'\section{Model configurations}'),encoding='utf-8')
p2=OUT/'Chapter2/Chapter2.tex'
p2.write_text(p2.read_text().replace(r'\section{From image classification to area measurement}',r'\section{Classification and area measurement}').replace(r'\section{Why coverage and overlap are separate targets}',r'\section{Coverage and spatial overlap}'),encoding='utf-8')
p8=OUT/'Chapter8/Chapter8.tex';s8=p8.read_text()
s8=s8.replace(r'\section{Data and numerical checks}',algorithm+'\n\n'+r'\section{Data and numerical checks}')
p8.write_text(s8,encoding='utf-8')

p6=OUT/'Chapter6/Chapter6.tex';s6=p6.read_text()
s6=s6.replace('{images/validation.png}','{images/validation.pdf}').replace('{images/scatter.png}','{images/scatter.pdf}')
s6=s6.replace('Both axes retain the full percentage scale to show earlier overestimation.',r'Both horizontal axes span 0--25\%; the earlier vertical axis spans 0--100\% and the selected-model vertical axis 0--25\%, explicitly showing both overestimation and target detail.')
qual=r'''\begin{figure}[p]
\centering\includegraphics[width=\textwidth]{images/qualitative-a.png}
\caption{Fixed median-reference examples for Dirt, Droppings and Branch. Each column shows the photo, supplied reference and selected-system overlay. Selection ignores prediction quality. De-Solar images/masks: SolarFormer++ authors~\cite{duran}; crops and overlays: this project.}
\label{fig:qualitative}
\end{figure}
\begin{figure}[p]
\centering\includegraphics[width=0.667\textwidth]{images/qualitative-b.png}
\caption{Fixed median-reference examples for Leaves and Paper, at the same per-column scale as Figure~\ref{fig:qualitative}. Existing references and predictions remain separate. De-Solar images/masks: SolarFormer++ authors~\cite{duran}.}
\label{fig:qualitative-extra}
\end{figure}'''
s6=re.sub(r'\\begin\{figure\}\[t\]\s*\\centering\\includegraphics\[width=0\.89.*?\\end\{figure\}',lambda m:qual,s6,flags=re.S)
s6=s6.replace(r'Figure~\ref{fig:qualitative} uses examples fixed by reference coverage.',r'Figures~\ref{fig:qualitative} and~\ref{fig:qualitative-extra} use examples fixed by reference coverage.')
s6=re.sub(r'(^Figures~\\ref\{fig:qualitative\}[^\n]+)',lambda m:r'\begin{samepage}'+'\n'+m.group(1)+r'\par'+'\n'+r'\end{samepage}',s6,flags=re.M)
p6.write_text(s6,encoding='utf-8')

# Short list entries preserve full explanatory captions alongside each object.
shorts={
 'tab:split':'Audited De-Solar cohorts and similarity groups',
 'tab:configuration':'Configured source models and selected thresholds',
 'tab:source':'Initial four-system source comparison',
 'tab:selection':'UAV validation-selected checkpoints and thresholds',
 'tab:uav':'Matched seven-system UAV test comparison',
 'tab:category':'Selected-model results by obstruction category',
 'tab:soil':'Separate SoilingNet original-photo test',
 'fig:validation':'UAV validation trajectories',
 'fig:scatter':'Matched coverage estimates with explicit axis scales',
 'fig:qualitative':'Dirt, Droppings and Branch examples',
 'fig:qualitative-extra':'Leaves and Paper examples',
}
for p in OUT.glob('Chapter*/*.tex'):
    s=p.read_text();offset=0
    while True:
        start=s.find(r'\caption{',offset)
        if start<0:break
        opening=start+len(r'\caption');depth=0;end=None
        for k in range(opening,len(s)):
            if s[k]=='{':depth+=1
            elif s[k]=='}':
                depth-=1
                if depth==0:end=k+1;break
        label=re.search(r'\\label\{([^}]+)\}',s[end:end+100])
        if label and label.group(1) in shorts:
            short='['+shorts[label.group(1)]+']'
            s=s[:opening]+short+s[opening:];end+=len(short)
        offset=end
    p.write_text(s,encoding='utf-8')
ap=OUT/'Appendices/Appendices.tex'
ap.write_text(r'\fancyhead[R]{\small\thechapter.\ \leftmark}'+'\n'+ap.read_text(),encoding='utf-8')

# Repository appendix follows the peer report's practical reproducibility format.
# The main research chapters and their recorded numerical content are untouched.
a=ap.read_text(encoding='utf-8')
worked,ledger=a.split(r'\chapter{Protocol and Evidence Ledger}',1)
protocol_table=re.search(r'\\begin\{table\}.*?\\end\{table\}',ledger,re.S).group()
repro=r'''\chapter{Reproducibility Information}
\section{Project repository}
The project code and supporting research materials are available on GitHub:
\begin{flushleft}\small
\url{https://github.com/ghosharkaprava02/solar-panel-stain-detection_computer-vision}
\end{flushleft}
The repository preserves the original prototype and adds the completed study in \path{segmentation-study/}, the JavaScript/ONNX prototype in \path{stain-coverage-js/}, and earlier detection experiments in \path{solar-real-data/}. It includes training and evaluation scripts, tests, frozen protocols, histories, per-image results, reports and presentations. The root README identifies the current application and distinguishes the historical prototype claims from the audited findings.

\section{Running the application}
Install Python 3.12 on Windows and clone the complete repository. From its root, run:
\begin{verbatim}
powershell -ExecutionPolicy Bypass -File setup-project.ps1
powershell -ExecutionPolicy Bypass -File start-project.ps1
\end{verbatim}
Setup restores the included checkpoint files from their versioned binary parts, verifies their SHA-256 values and installs application dependencies. Upload a photograph, select the required profile and assess the full image or an optional four-corner planar region. Retraining is not required for inference.

Original image/mask corpora are retrieved from their attributed author sources rather than republished. Built-in real-data examples and data-dependent tests require this restoration. The root \path{docs/REPRODUCIBILITY.md} and study \path{RUNBOOK.md} give acquisition, preparation, training, evaluation and test commands. The repository's \path{MODEL_ARTIFACTS.json} records the exact checkpoint hashes.

\section{Recorded protocol summary}
'''+protocol_table+r'''

\section{Retained experimental evidence}
Within \path{segmentation-study/}, the source comparison is in \path{runs/pilot_v2/comparison.json}; UAV selection and matched results are in \path{runs/desolar_v1/selection.json} and \path{runs/desolar_v1/results.json}. The separate controlled-camera study is in \path{runs/soilingnet_v1/results.json}. Manifests under \path{data/} record source identities, assessed geometry and frozen partitions. Verification records include \path{submission/REAL_DATA_VERIFICATION.json} and \path{paper-2026-12-17/TECHNICAL_REVIEW.json}.

The scripts and retained checkpoints support reproduction of the recorded study. They do not establish independent-site accuracy, a validated cleaning-cost threshold or a completed general-3D system. Source-data and pretraining terms remain separate from public code access.
'''
ap.write_text(worked+repro,encoding='utf-8')

source_files={str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*') if p.is_file() and p.suffix in ['.tex','.bib','.png']}
(HERE/'REPORT_SOURCE_MANIFEST.json').write_text(json.dumps({'pageLimit':40,'template':'Generic Report Template.zip','paperSourceSha256':hashlib.sha256(PAPER_SOURCE.read_bytes()).hexdigest(),'paperSourceSnapshot':PAPER_SOURCE.name,'sourceFiles':source_files,'newTraining':False,'declarationIncluded':True},indent=2),encoding='utf-8')
print('Report source created:',len(source_files),'files; ten chapters, front matter, bibliography and appendices.')

if __name__=='__main__':
    pass
