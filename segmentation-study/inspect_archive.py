import zipfile,re,collections,io,json
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
with zipfile.ZipFile(root/'data/raw/Translucent_Dataset.zip') as z:
    names=[n for n in z.namelist() if '/Image/' in n and n.endswith('.jpg')]
    prefixes=collections.Counter(n.split('/')[-1].split('solar_')[0] for n in names)
    pattern=re.compile(r'^(?P<prefix>panel\d+_)?(?P<base>solar_.+?_L_[-+eE\d.]+_I_[-+eE\d.]+)(?:_(?P<aug>\d+))?\.jpg$')
    groups=collections.defaultdict(list)
    for n in names:
        m=pattern.fullmatch(Path(n).name)
        if not m:raise ValueError(n)
        groups[m['base']].append(n)
    sample=[g[0] for g in list(groups.values())[:6]]
    sample += [n for n in names if Path(n).name.startswith('solar_')][:3]
    canvas=Image.new('RGB',(900,900),'white');draw=ImageDraw.Draw(canvas)
    for k,n in enumerate(sample):
        im=Image.open(io.BytesIO(z.read(n))).convert('RGB').resize((140,250))
        ma=Image.open(io.BytesIO(z.read(n.replace('/Image/','/Mask/')))).convert('RGB').resize((140,250))
        x=(k%3)*300;y=(k//3)*300;canvas.paste(im,(x,y));canvas.paste(ma,(x+145,y));draw.text((x,y+255),Path(n).name[:35],fill='black')
    canvas.save(root/'data/raw/mask-examples.jpg')
    info={'pairs':len(names),'prefixes':dict(prefixes),'families':len(groups),'familySizes':dict(collections.Counter(len(g) for g in groups.values())),'sampleFamilies':list(groups)[:5], 'imageSize':Image.open(io.BytesIO(z.read(names[0]))).size}
    (root/'data/raw/structure.json').write_text(json.dumps(info,indent=2));print(json.dumps(info,indent=2))

