import http from 'node:http';
import { readFile, writeFile, mkdir, rename } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { randomUUID, createHash } from 'node:crypto';
import { sharp } from './runtime.mjs';
import { safeId } from './audit.mjs';
import { validateAnnotation } from './annotation.mjs';
import { readProposal, proposalLineage } from './proposal-store.mjs';
export async function createReviewServer(root = fileURLToPath(new URL('.', import.meta.url)), port = Number(process.env.SOLAR_REVIEW_PORT || 4175)) {
const manifest = JSON.parse(await readFile(join(root, 'data/processed/manifest.json')));
const audit = JSON.parse(await readFile(join(root, 'data/audit/preparation_report.json')));
const pilot = audit.pilot.ids.map(id => manifest.find(row => row.id === id));
let host = `127.0.0.1:${port}`;
const busy = new Set();
async function latest(id) {
  try {
    const pointer = JSON.parse(await readFile(join(root,'data/annotations',id,'latest.json')));
    if (!/^[0-9a-f-]{36}$/.test(pointer.revision)) throw new Error('Invalid saved revision.');
    const dir = join(root,'data/annotations',id,pointer.revision);
    const metadata = JSON.parse(await readFile(join(dir,'annotation.json')));
    const mask = await sharp(join(dir,'mask.png')).greyscale().raw().toBuffer();
    return { ...metadata, maskBase64: mask.toString('base64') };
  } catch (error) { if (error.code === 'ENOENT') return null; throw error; }
}
function reply(res,status,body,type='application/json') {
  res.writeHead(status,{'Content-Type':type,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
    'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'"});
  res.end(type === 'application/json' ? JSON.stringify(body) : body);
}
const server = http.createServer(async(req,res)=> {
  try {
    if (req.headers.host !== host || (req.headers.origin && req.headers.origin !== `http://${host}`)) return reply(res,403,{error:'Local same-origin requests only.'});
    const path = new URL(req.url,`http://${host}`).pathname;
    const staticFiles = { '/':'index.html','/app.mjs':'app.mjs','/style.css':'style.css' };
    if (req.method === 'GET' && staticFiles[path]) {
      const types = { 'index.html':'text/html; charset=utf-8','app.mjs':'text/javascript','style.css':'text/css' };
      return reply(res,200,await readFile(join(root,'public',staticFiles[path])),types[staticFiles[path]]);
    }
    if (req.method === 'GET' && path === '/api/manifest') {
      const rows=[];
      for (const record of pilot) { const saved=await latest(record.id); rows.push({...record,annotationStatus:saved?.status||'unstarted',revision:saved?.revision||null}); }
      return reply(res,200,{records:rows,audit});
    }
    const match=path.match(/^\/api\/(image|annotation|diagnostic|proposal)\/(ROI_\d+)$/);
    if (!match) return reply(res,404,{error:'Unknown route.'});
    const [,action,id]=match; safeId(id);
    const record=pilot.find(row=>row.id===id);
    if (!record) return reply(res,404,{error:'Only training pilot images are available in this review session.'});
    if (req.method==='GET' && action==='image') return reply(res,200,await readFile(join(root,record.image)),'image/jpeg');
    if (req.method==='GET' && action==='diagnostic') return reply(res,200,await readFile(join(root,'data/diagnostics',id,'overlay.png')),'image/png');
    if (req.method==='GET' && action==='annotation') return reply(res,200,await latest(id));
    if (req.method==='GET' && action==='proposal') return reply(res,200,await readProposal(root,record));
    if (req.method!=='POST' || action!=='annotation') return reply(res,405,{error:'Method not supported.'});
    let total=0; const chunks=[];
    for await (const chunk of req) { total+=chunk.length; if (total>2_000_000) return reply(res,413,{error:'Annotation exceeds 2 MB.'}); chunks.push(chunk); }
    let input;
    try { input=JSON.parse(Buffer.concat(chunks).toString('utf8')); } catch { return reply(res,400,{error:'Invalid JSON.'}); }
    if (busy.has(id)) return reply(res,409,{error:'Another save is in progress. Reload before saving.'});
    busy.add(id);
    try {
      const previous=await latest(id);
      if ((input.expectedRevision??null)!==(previous?.revision??null)) return reply(res,409,{error:'This image changed in another session. Reload before saving.'});
      const validated=validateAnnotation(input,record);
      const proposal=input.proposalId?await readProposal(root,record):null;
      const lineage=proposalLineage(previous,proposal,input.proposalId,input.status,input.proposalAcknowledged);
      const sourceSha256=createHash('sha256').update(await readFile(join(root,record.image))).digest('hex');
      if (sourceSha256!==record.sha256) throw new Error('Source image changed. Prepare and audit data again.');
      const revision=randomUUID(); const dir=join(root,'data/annotations',id,revision);
      await mkdir(dir,{recursive:true});
      const png=await sharp(validated.mask,{raw:{width:record.width,height:record.height,channels:1}}).png().toBuffer();
      const metadata={...validated.metadata,id,revision,previousRevision:previous?.revision??null,sourceSha256,
        annotationMethod:lineage?'Human review/editing of machine-assisted training draft':'Manual painting without model-mask initialization',
        annotationProvenance:lineage,proposalAcknowledged:lineage?input.proposalAcknowledged===true:false,
        width:record.width,height:record.height,maskSha256:createHash('sha256').update(png).digest('hex'),savedAt:new Date().toISOString()};
      await writeFile(join(dir,'mask.png'),png,{flag:'wx'});
      await writeFile(join(dir,'annotation.json'),JSON.stringify(metadata,null,2),{flag:'wx'});
      const pointer=join(root,'data/annotations',id,`latest-${revision}.tmp`);
      await writeFile(pointer,JSON.stringify({revision}));
      await rename(pointer,join(root,'data/annotations',id,'latest.json'));
      return reply(res,200,metadata);
    } finally { busy.delete(id); }
  } catch(error) { console.error(error.message); if (!res.headersSent) reply(res,error.code==='ENOENT'?404:400,{error:error.message}); else res.end(); }
});
await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,'127.0.0.1',resolve);});
host=`127.0.0.1:${server.address().port}`;
return server;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const server=await createReviewServer();
  console.log(`Solar annotation review: http://127.0.0.1:${server.address().port}`);
}
