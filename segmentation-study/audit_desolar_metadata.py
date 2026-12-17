"""Read-only capture-provenance audit; voltage values never select a model."""
import datetime,hashlib,io,json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1';NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def main():
    path=DATA/'Voltage Data.zip';result={}
    with zipfile.ZipFile(path)as outer:
        for name in outer.namelist():
            if not name.endswith('.xlsx'):continue
            with zipfile.ZipFile(io.BytesIO(outer.read(name)))as workbook:
                shared=[]
                if 'xl/sharedStrings.xml'in workbook.namelist():shared=[''.join(t.text or ''for t in si.findall('.//s:t',NS))for si in ET.fromstring(workbook.read('xl/sharedStrings.xml')).findall('s:si',NS)]
                sheet=ET.fromstring(workbook.read('xl/worksheets/sheet1.xml'));records=[]
                for row in sheet.findall('.//s:row',NS):
                    cells={}
                    for cell in row.findall('s:c',NS):
                        v=cell.find('s:v',NS);value=v.text if v is not None else''.join(t.text or ''for t in cell.findall('.//s:t',NS));cells[''.join(x for x in cell.get('r','')if x.isalpha())]=shared[int(value)]if cell.get('t')=='s'and value else value
                    try:stamp=datetime.datetime.fromisoformat(cells.get('A',''))
                    except (TypeError,ValueError):continue
                    records.append({'time':stamp.isoformat(),'imagePath':cells.get('D','')})
                times=sorted(datetime.datetime.fromisoformat(r['time'])for r in records);gaps=[(b-a).total_seconds()for a,b in zip(times,times[1:])if b>a]
                result[Path(name).name]={'parsedRows':len(records),'dates':sorted({t.date().isoformat()for t in times}),'minimumPositiveTimestampGapSeconds':min(gaps)if gaps else None,'gapsBelowOneSecond':sum(g<1 for g in gaps),'pathExamples':[r['imagePath']for r in records[:3]]}
    index=json.loads((DATA/'cropped-archive-index.json').read_text());names=index['names'];report={'date':'2026-12-13','metadataZipSha256':hashlib.sha256(path.read_bytes()).hexdigest(),'metadataBytes':path.stat().st_size,'workbooks':result,'croppedArchiveIndexOnly':{'publicFileId':index['sourcePublicFileId'],'rangeBytes':index['rangeBytes'],'entries':len(names),'hasTimestampNames':any('2023-'in n or'2024-'in n for n in names),'foldNames':sorted({n.split('/')[3]for n in names if len(n.split('/'))>4}),'note':'Only a public HTTP range containing the ZIP central directory was retrieved. Full cropped archive not downloaded or CRC-verified. Fold folders are not assumed to be independent capture sessions or physical panels.'},'conclusion':'Metadata confirms rapid sequence acquisition and limited collection dates. A verified crosswalk from numeric model-release crops to original timestamp/flight IDs was not recovered. Similarity components reduce detected overlap, but do not establish temporal/configuration/site independence. No voltage/energy variable is used to select or validate stain area.'}
    (DATA/'metadata-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
