export function detectionGroups(records,edges){
 const parent=new Map(records.map(r=>[r.id,r.id]));
 const find=id=>{if(!parent.has(id))throw new Error('Similarity edge references an unknown image.');let p=id;while(parent.get(p)!==p)p=parent.get(p);return p;};
 const union=(a,b)=>{a=find(a);b=find(b);if(a!==b)parent.set(a<b?b:a,a<b?a:b);};
 const sha=new Map();for(const r of records){if(sha.has(r.sha256))union(r.id,sha.get(r.sha256));else sha.set(r.sha256,r.id);}
 for(const e of edges){if(e.distance<=6)union(e.left,e.right);}
 const grouped=new Map();for(const r of records){const id=find(r.id);if(!grouped.has(id))grouped.set(id,[]);grouped.get(id).push(r);}
 const groups=[...grouped].sort(([a],[b])=>a.localeCompare(b)).map(([id,rows])=>({id,members:rows.map(r=>r.id),split:rows.some(r=>r.originalSplit==='test')?'test':rows.some(r=>r.originalSplit==='valid')?'val':'train'}));
 const rows=records.map(r=>{const group=groups.find(g=>g.members.includes(r.id));return{...r,experimentGroup:group.id,experimentSplit:group.split};});
 return{groups,records:rows};
}
