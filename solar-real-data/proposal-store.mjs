import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { sharp } from './runtime.mjs';
import { validateAnnotation } from './annotation.mjs';
export async function readProposal(root,record){
 try{
  const dir=join(root,'data/proposals',record.id);
  const proposal=JSON.parse(await readFile(join(dir,'proposal.json')));
  const png=await readFile(join(dir,'mask.png'));
  if(proposal.id!==record.id||proposal.sourceSha256!==record.sha256||proposal.maskSha256!==createHash('sha256').update(png).digest('hex'))throw new Error('Proposal provenance mismatch. Regenerate drafts.');
  const mask=await sharp(png).greyscale().raw().toBuffer();
  validateAnnotation({status:'draft',corners:proposal.corners,targetScope:'visible_region',maskBase64:mask.toString('base64')},record);
  return{...proposal,maskBase64:mask.toString('base64')};
 }catch(error){if(error.code==='ENOENT')return null;throw error;}
}
export function proposalLineage(previous,proposal,requestedId,status,acknowledged){
 let lineage=previous?.annotationProvenance||null;
 if(requestedId){
  if(!proposal||requestedId!==proposal.proposalId)throw new Error('Unknown or stale machine proposal. Reload before saving.');
  lineage={kind:'machine_assisted',proposalId:proposal.proposalId,method:proposal.method,sourceSha256:proposal.sourceSha256,originalMaskSha256:proposal.maskSha256};
 }
 if(lineage&&status==='reviewed'&&acknowledged!==true)throw new Error('Confirm that you inspected and corrected the machine suggestions before approving.');
 return lineage;
}
