import {readFile,writeFile,mkdir,rename,unlink} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';import {join} from 'node:path';import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('.',import.meta.url)),dir=join(root,'data/raw/uav_soiling');
const url='https://files.cdn-files-a.com/uploads/8291626/normal_6aa6510870fd9.zip';
const expected='3cb9fc3a605cf76905134815e386dd1278993f8bd1fd9877da0f268f2f71a4cd';
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const target=join(dir,'authors_archive.zip');await mkdir(dir,{recursive:true});
try{const bytes=await readFile(target);if(hash(bytes)!==expected)throw new Error('Existing source archive hash mismatch.');console.log('Verified existing public authors archive: 19,167,613 bytes; SHA-256 matches. No re-download required.');process.exit(0);}catch(e){if(e.code!=='ENOENT')throw e;}
const response=await fetch(url);if(!response.ok)throw new Error(`Download failed: ${response.status}`);
const bytes=Buffer.from(await response.arrayBuffer());if(bytes.length>100_000_000||hash(bytes)!==expected)throw new Error('Archive size/hash differs from the audited version.');
const temp=target+'.partial-'+randomUUID();try{await writeFile(temp,bytes,{flag:'wx'});await rename(temp,target);}finally{await unlink(temp).catch(e=>{if(e.code!=='ENOENT')throw e;});}
await writeFile(join(dir,'source.json'),JSON.stringify({sourcePage:'https://www.ia-cobotics.com/research-projects/ai-driven-sola-panel-inspection',archiveUrl:url,paper:'https://doi.org/10.3390/s25030738',accessed:new Date().toISOString(),bytes:bytes.length,sha256:expected},null,2));
console.log('Downloaded and verified public dataset. No login or annotation required.');
