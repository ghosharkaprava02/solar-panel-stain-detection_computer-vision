"""Loopback research app: explicit whole-image or four-corner planar assessment."""
import argparse,base64,io,json,mimetypes,uuid,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
import numpy as np,cv2
ROOT=Path(__file__).resolve().parent;BUNDLE=None;BUNDLE_SIGNATURE=None;INFERENCE_LOCK=threading.Lock()
def example(name):
    if name=='real_uav':
        m=json.loads((ROOT/'data/desolar_v1/manifest.json').read_text());rows=sorted([r for r in m['records']if r['included']and r['split']=='test'and r['category']=='Dirt'],key=lambda r:r['stainFraction']);row=rows[len(rows)//2]
        return ROOT/'data/desolar_v1'/row['image'],{**row,'referenceFolder':'data/desolar_v1','referenceScope':'De-Solar existing author mask on a supplied panel crop. The fully labelled assessment rectangle is derived from author validity labels; this is a held-out evaluation demonstration, not an unseen random field photograph.'}
    if name=='source_panel':
        m=json.loads((ROOT/'data/prepared_v2/manifest.json').read_text());rows=sorted([r for r in m['records']if r['split']=='test'],key=lambda r:r['stainFraction']);row=rows[len(rows)//2]
        return ROOT/'data/prepared_v2'/row['image'],row
    if name=='real_dust':return ROOT/'data/external_pvsdl/daa0dda3db5bcf6d28134addbb7afb401738f121b61f9aecd74912e3bab0f999.jpg',None
    if name in ['real_reference','real_disagreement']:
        m=json.loads((ROOT/'data/figure_reference_v1/manifest.json').read_text());rows=sorted([r for r in m['records']if r['included']],key=lambda r:r['referenceCoveragePct']);row=rows[len(rows)//2]
        if name=='real_disagreement':row=next(r for r in rows if r['id']=='figure16-06')
        return ROOT/'data/figure_reference_v1'/row['image'],{**row,'referenceFolder':'data/figure_reference_v1','referenceScope':'Published Figure 16 raster reference; seven author-selected real-panel examples only. Figure extraction/resampling is approximate, not a representative field benchmark.'}
    raise ValueError('Unknown example image.')
def optional_json(relative):
    path=ROOT/relative
    return json.loads(path.read_text())if path.exists()else None
class Handler(BaseHTTPRequestHandler):
    def setup(self):super().setup();self.connection.settimeout(30)
    def send(self,status,body,kind='application/json'):
        if not isinstance(body,bytes):body=json.dumps(body).encode('utf-8')
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
    def do_GET(self):
        path=urlsplit(self.path).path
        assets={'/':'index.html','/app.js':'app.js','/style.css':'style.css','/request.mjs':'request.mjs','/geometry.mjs':'geometry.mjs'}
        if path in assets:
            name=assets[path];mime='text/html; charset=utf-8'if name.endswith('.html')else'text/css; charset=utf-8'if name.endswith('.css')else'text/javascript; charset=utf-8'
            return self.send(200,(ROOT/'web'/name).read_bytes(),mime)
        if path=='/api/health':return self.send(200,{'status':'ready','predictionBusy':INFERENCE_LOCK.locked()})
        if path in ['/demo/source_panel','/demo/real_dust','/demo/real_reference','/demo/real_disagreement','/demo/real_uav']:
            image,_=example(path.rsplit('/',1)[-1]);return self.send(200,image.read_bytes(),mimetypes.guess_type(image.name)[0]or'image/png')
        if path=='/api/results':
            from real_data_model import uav_evidence
            comparison=optional_json('runs/pilot_v2/comparison.json')
            if comparison is None:return self.send(200,{'status':'training','message':'The segmentation benchmark is training.'})
            return self.send(200,{'status':'complete','comparison':comparison,'external':optional_json('runs/pilot_v2/external-classification.json'),'adaptation':optional_json('runs/adaptation_v1/results.json'),
              'improvement':optional_json('runs/improvement_v2/results.json'),'photometric':optional_json('runs/pixel_model_v1/results.json'),'screening':optional_json('runs/screening_v1/results.json'),'refinement':optional_json('runs/refinement_v1/results.json'),'controlledCoverage':optional_json('runs/coverage_extension_v1/results.json'),'microscopyCoverage':optional_json('runs/microscopy_rr2/results.json'),'publishedFigureCoverage':optional_json('runs/published_figure_v1/results.json'),'uavCoverage':uav_evidence()})
        if path.startswith('/outputs/'):
            parts=path.split('/');allowed=['panel.png','mask.png','overlay.png','source-overlay.png','input.png','raw-mask.png','reference-mask.png','prediction.json','assessment.json']
            if len(parts)!=4 or len(parts[2])!=32 or any(c not in '0123456789abcdef'for c in parts[2])or parts[3]not in allowed:return self.send(404,{'error':'File not found'})
            file=ROOT/'runs/app'/parts[2]/parts[3]
            if file.exists():return self.send(200,file.read_bytes(),mimetypes.guess_type(file.name)[0]or'application/octet-stream')
        self.send(404,{'error':'File not found'})
    def do_POST(self):
        global BUNDLE,BUNDLE_SIGNATURE
        if self.path not in ['/api/predict','/api/example']:return self.send(404,{'error':'Unknown operation'})
        try:
            origin=self.headers.get('Origin')
            if origin and origin not in [f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}']:return self.send(403,{'error':'Use the local application page.'})
            length=int(self.headers.get('Content-Length','0'))
            if length>12_000_000:return self.send(413,{'error':'Choose an image smaller than 8 MB.'})
            data=json.loads(self.rfile.read(length))if length else{}
            example_id=data.get('exampleId')or('source_panel'if self.path=='/api/example'else None);reference=None
            previous_id=data.get('previousOutputId')
            if example_id:path,reference=example(example_id);raw=None
            elif previous_id:
                if not isinstance(previous_id,str)or len(previous_id)!=32 or any(c not in '0123456789abcdef'for c in previous_id):raise ValueError('Invalid saved assessment identifier.')
                path=ROOT/'runs/app'/previous_id/'input.png'
                if not path.exists():raise ValueError('Saved assessment image is unavailable. Upload it again.')
                saved=optional_json('runs/app/'+previous_id+'/assessment.json');saved_reference=saved.get('reference')if saved else None
                if saved_reference:
                    for folder in ['data/prepared_v2','data/figure_reference_v1','data/desolar_v1']:
                        manifest=optional_json(folder+'/manifest.json')
                        if manifest:
                            row=next((r for r in manifest['records']if r['id']==saved_reference['id']),None)
                            if row:reference={**row,'referenceFolder':folder,'referenceScope':saved_reference['scope']};break
                raw=None
            else:
                raw=base64.b64decode(data['image'],validate=True)
                if len(raw)>8_000_000:return self.send(413,{'error':'Choose an image smaller than 8 MB.'})
                im=Image.open(io.BytesIO(raw))
                if im.width*im.height>20_000_000:raise ValueError('Choose an image below 20 megapixels.')
                if min(im.size)<16:raise ValueError('The photo is too small. Use at least 16 pixels on each side.')
                im.verify()
            mode=data.get('assessmentMode')or('crop'if data.get('panelCrop')else'image');corners=data.get('cornersNormalized');threshold=float(data.get('threshold',10.));detection_profile=data.get('detectionProfile','balanced')
            if detection_profile not in ['balanced','sensitive','uav']:raise ValueError('Choose a supported detection profile.')
            if mode not in ['image','four_points','crop','auto']:raise ValueError('Choose entire image or four panel corners.')
            if not np.isfinite(threshold)or not 0<=threshold<=100:raise ValueError('Review threshold must be between 0 and 100%.')
            from predict import load_bundle,predict_image
            if not INFERENCE_LOCK.acquire(blocking=False):return self.send(429,{'error':'Another image is being analysed. Please retry shortly.'})
            try:
                signature=(detection_profile,tuple((str(p),p.stat().st_mtime_ns)for p in [ROOT/'runs/improvement_v2/results.json',ROOT/'runs/pixel_model_v1/results.json',ROOT/'runs/screening_v1/results.json',ROOT/'runs/refinement_v1/results.json',ROOT/'runs/coverage_extension_v1/results.json',ROOT/'runs/desolar_v1/results.json']if p.exists()))
                if BUNDLE is None or signature!=BUNDLE_SIGNATURE:BUNDLE=load_bundle(detection_profile);BUNDLE_SIGNATURE=signature
                key=uuid.uuid4().hex;dest=ROOT/'runs/app'/key;dest.mkdir(parents=True)
                if raw is not None:path=dest/'input-image';path.write_bytes(raw)
                result=predict_image(path,dest,mode in ['image','crop'],threshold,BUNDLE,mode=mode,corners=corners,check_stability=data.get('checkStability',True) is not False)
            finally:INFERENCE_LOCK.release()
            response={'prediction':result,'outputId':key}
            if reference is not None and result['status']=='experimental_prediction':
                ref=np.asarray(Image.open(ROOT/reference.get('referenceFolder','data/prepared_v2')/reference['mask']).convert('L'))>=128
                if result.get('geometry'):ref=cv2.warpPerspective(ref.astype('uint8'),np.asarray(result['geometry']['homography']),tuple(result['assessedSize']),flags=cv2.INTER_NEAREST)>0
                Image.fromarray(ref.astype('uint8')*255).save(dest/'reference-mask.png');pct=100*float(ref.mean())
                response['reference']={'coveragePct':pct,'absoluteCoverageErrorPP':abs(pct-result['coveragePct']),'id':reference['id'],'scope':reference.get('referenceScope','Existing author mask for this benchmark example, transformed with the same selected geometry.')}
            (dest/'assessment.json').write_text(json.dumps(response,indent=2),encoding='utf-8')
            self.send(200,response)
        except (ValueError,KeyError,OSError,TypeError)as error:self.send(400,{'error':str(error)})
        except Exception as error:print(type(error).__name__,str(error),flush=True);self.send(500,{'error':'Prediction failed. Check the local server log.'})
def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=4180);a=p.parse_args();server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    print(f'SolarSight: http://127.0.0.1:{a.port}',flush=True);server.serve_forever()
if __name__=='__main__':main()
