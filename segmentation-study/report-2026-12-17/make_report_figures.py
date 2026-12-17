"""Vector plots from frozen records; no inference, fitting or retuning."""
import collections
import json
from pathlib import Path
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=HERE/'source/images'
OUT.mkdir(exist_ok=True)
WIDTH=345
COLOURS=['#315e48','#6e7f80','#bb7445','#625c91']
pdfmetrics.registerFont(TTFont('ReportSans',r'C:/Windows/Fonts/arial.ttf'))

def read(p):return json.loads((ROOT/p).read_text())
def txt(c,x,y,s,size=8,align='left'):
    c.setFillColor(HexColor('#18241f'));c.setFont('ReportSans',size)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,y,s)

def axes(c,x,y,w,h,xlim,ylim,xticks,yticks,title,xlabel,ylabel):
    c.setStrokeColor(HexColor('#202b25'));c.setLineWidth(.6)
    c.line(x,y,x+w,y);c.line(x,y,x,y+h)
    def point(a,b):return (x+(a-xlim[0])/(xlim[1]-xlim[0])*w,y+(b-ylim[0])/(ylim[1]-ylim[0])*h)
    for v in xticks:
        xx,_=point(v,ylim[0]);c.line(xx,y,xx,y-3);txt(c,xx,y-13,str(v),7.5,'center')
    for v in yticks:
        _,yy=point(xlim[0],v);c.line(x-3,yy,x,yy);txt(c,x-6,yy-2.5,f'{v:g}',7.5,'right')
    txt(c,x+w/2,y+h+12,title,8.5,'center')
    txt(c,x+w/2,y-29,xlabel,8,'center')
    c.saveState();c.translate(x-31,y+h/2);c.rotate(90);txt(c,0,0,ylabel,8,'center');c.restoreState()
    return point

def polyline(c,points,colour):
    c.setStrokeColor(HexColor(colour));c.setFillColor(HexColor(colour));c.setLineWidth(1)
    path=c.beginPath();path.moveTo(*points[0])
    for point in points[1:]:path.lineTo(*point)
    c.drawPath(path)
    for point in points:c.circle(*point,1.8,stroke=0,fill=1)

d=read('runs/desolar_v1/results.json')
c=canvas.Canvas(str(OUT/'validation.pdf'),pagesize=(WIDTH,232),initialFontName='ReportSans')
pa=axes(c,37,64,115,135,(1,6),(0,2.1),range(1,7),[0,.5,1,1.5,2],'Coverage error','Epoch','Validation MAE (pp)')
pb=axes(c,213,64,115,135,(1,6),(.4,1),range(1,7),[.4,.6,.8,1],'Foreground overlap','Epoch','Validation Dice')
names=[]
for colour,candidate in zip(COLOURS,d['selection']['candidates']):
    h=read('runs/desolar_v1/'+candidate['key']+'/history.json')
    polyline(c,[pa(r['epoch'],r['bestValidation']['categoryMacroCoverageMAE_PP']) for r in h],colour)
    polyline(c,[pb(r['epoch'],r['bestValidation']['categoryMacroDice']) for r in h],colour)
    names.append(('U-Net' if candidate['key'].startswith('unet') else 'SegFormer')+(' + area' if candidate['key'].endswith('_area') else ' standard'))
c.setStrokeColor(HexColor('#6e7f80'));c.setDash(3,2);c.line(*pb(1,.6),*pb(6,.6));c.setDash()
for i,(name,colour) in enumerate(zip(names,COLOURS)):
    x=15+(i%2)*170;y=17-(i//2)*12
    c.setStrokeColor(HexColor(colour));c.setLineWidth(1.3);c.line(x,y+2,x+13,y+2);txt(c,x+18,y,name,8)
c.showPage();c.save()

palette={'Dirt':COLOURS[0],'Droppings':COLOURS[2],'Branch':COLOURS[1],'Leaves':'#8c9249','Paper':COLOURS[3]}
c=canvas.Canvas(str(OUT/'scatter.pdf'),pagesize=(WIDTH,230),initialFontName='ReportSans')
for i,(key,title,ylim,yticks) in enumerate([
    ('previous_deployed_balanced','Earlier Balanced',(0,100),[0,25,50,75,100]),
    (d['selectedKey'],'Selected UAV model',(0,25),[0,5,10,15,20,25])]):
    point=axes(c,37+i*176,70,115,130,(0,25),ylim,[0,10,20],yticks,title,'Reference (%)','Prediction (%)')
    c.setStrokeColor(HexColor('#6e7f80'));c.setDash(3,2);c.line(*point(0,0),*point(25,25));c.setDash()
    groups=collections.defaultdict(list)
    for r in d['results'][key]['perImage']:groups[r['group']].append(r)
    assert len(groups)==159
    for group in groups.values():
        r=min(group,key=lambda z:z['id'])
        assert 0<=r['referenceCoveragePct']<=25 and ylim[0]<=r['coveragePct']<=ylim[1]
        c.setFillColor(HexColor(palette[r['category']]))
        c.circle(*point(r['referenceCoveragePct'],r['coveragePct']),1.7,stroke=0,fill=1)
for i,(name,colour) in enumerate(palette.items()):
    x=14+(i%3)*113;y=24-(i//3)*13
    c.setFillColor(HexColor(colour));c.circle(x,y+2,2,stroke=0,fill=1);txt(c,x+7,y,name,8)
txt(c,WIDTH/2,224,'Different vertical scales are shown explicitly.',7,'center')
c.showPage();c.save()

# Divide the existing five-category montage without changing photograph/mask pixels.
# The cropped-away strip contains only the original two-line overall title.
with Image.open(OUT/'qualitative.png') as im:
    w,h=im.size;top=round(h*.065)
    im.crop((0,top,round(w*.6),h)).save(OUT/'qualitative-a.png')
    im.crop((round(w*.6),top,w,h)).save(OUT/'qualitative-b.png')
print('Created native-size vector plots and two readable qualitative panels from frozen evidence.')
