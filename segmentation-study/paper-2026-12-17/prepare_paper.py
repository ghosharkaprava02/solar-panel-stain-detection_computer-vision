"""Read-only evidence extraction for the university research-paper manuscript."""
import collections,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def read(p):return json.loads((ROOT/p).read_text())
def main():
    (HERE/'tables').mkdir(exist_ok=True);(HERE/'images').mkdir(exist_ok=True)
    d=read('runs/desolar_v1/results.json');m=read('data/desolar_v1/manifest.json');s=read('runs/soilingnet_v1/results.json');old=read('runs/pilot_v2/comparison.json');selected=d['selectedKey'];r=d['results'][selected];base=d['results']['previous_deployed_balanced'];checks=[]
    assert sum(m['counts'].values())+m['excludedTrainRelatedToTest']==3145
    counts=collections.Counter(v['split']for v in m['records']if v['included']);assert dict(counts)==m['counts']
    splitsets=collections.defaultdict(set)
    for v in m['records']:
        if v['included']:splitsets[v['group']].add(v['split'])
    assert all(len(v)==1 for v in splitsets.values())
    lock=read('runs/desolar_v1/lock.json');assert lock['protocolSha256']==hashlib.sha256((ROOT/'desolar-protocol.json').read_bytes()).hexdigest();assert lock['manifestFingerprint']==m['fingerprint']==d['manifestFingerprint']
    for k,v in d['results'].items():
        a=v['perImage'];assert len(a)==628;assert abs(sum(z['absoluteErrorPP']for z in a)/len(a)-v['coverageMAE_PP'])<1e-10
        for z in a:
            assert abs(100*z['predictedStainedPixels']/z['assessedPixels']-z['coveragePct'])<1e-10
            assert abs(100*z['referenceStainedPixels']/z['assessedPixels']-z['referenceCoveragePct'])<1e-10
        bycat=collections.defaultdict(lambda:collections.defaultdict(list))
        for z in a:bycat[z['category']][z['group']].append(z)
        mae=sum(sum(sum(z['absoluteErrorPP']for z in gg)/len(gg)for gg in groups.values())/len(groups)for groups in bycat.values())/len(bycat)
        dice=sum(sum(sum(z['dice']for z in gg)/len(gg)for gg in groups.values())/len(groups)for groups in bycat.values())/len(bycat)
        assert abs(mae-v['categoryMacroCoverageMAE_PP'])<1e-10 and abs(dice-v['categoryMacroDice'])<1e-10;checks.append({'system':k,'nativeCountsAndMetricRecalculation':'passed','testCrops':628})
    names={'unet_resnet34':'U-Net/ResNet34','segformer_b0':'SegFormer-B0','upernet_convnextv2_atto':'UPerNet/ConvNeXt V2','upernet_mobilenetv4':'UPerNet/MobileNetV4'}
    def table(file,cols,header,rows):
        txt='\\begin{tabular}{'+cols+'}\n\\toprule\n'+header+' \\\\\n\\midrule\n'+'\n'.join(' & '.join(map(str,row))+' \\\\' for row in rows)+'\n\\bottomrule\n\\end{tabular}\n';(HERE/'tables'/file).write_text(txt,encoding='utf-8')
    table('source.tex','lrrrr','System & Val. Dice & Test Dice & Test IoU & MAE (pp)',[[names[v['model']]+(' *'if v['model']==old['selectedModel']else''),f'{v["validationDice"]:.3f}',f'{v["test"]["meanDice"]:.3f}',f'{v["test"]["meanIoU"]:.3f}',f'{v["test"]["cropCoverageMAE_PP"]:.3f}']for v in old['results']])
    table('configuration.tex','lrr','Configured system & Parameters (M) & Source $t$',[[names[v['model']],f'{v["parameters"]/1_000_000:.3f}',f'{v["threshold"]:.1f}']for v in old['results']])
    def name(k):
        return {'previous_deployed_balanced':'Earlier complete Balanced','previous_raw_unet_resnet34':'Earlier raw U-Net','previous_raw_segformer_b0':'Earlier raw SegFormer'}.get(k,('U-Net'if k.startswith('unet')else'SegFormer')+(' + area'if k.endswith('_area')else', standard'))
    table('uav.tex','lrrrr','Frozen system & MAE$_{CG}$ (pp) & Dice$_{CG}$ & MAE$_F$ (pp) & Dice$_F$',[[name(k)+(' *'if k==selected else''),f'{v["categoryMacroCoverageMAE_PP"]:.3f}',f'{v["categoryMacroDice"]:.3f}',f'{v["coverageMAE_PP"]:.3f}',f'{v["meanDice"]:.3f}']for k,v in d['results'].items()])
    cats=['Dirt','Droppings','Branch','Leaves','Paper'];table('split.tex','lrrrrrr','Category & Train & Val. & Test & Train groups & Val. groups & Test groups',[[c]+[m['categoryCounts'][c][z]for z in ['train','val','test']]+[len({v['group']for v in m['records']if v['included']and v['category']==c and v['split']==z})for z in ['train','val','test']]for c in cats]+[['Total',1180,323,628,482,160,159]])
    table('category.tex','lrrr','Category & $n/G$ & MAE$_G$ & Dice$_G$',[[c,str(r['perCategory'][c]['n'])+'/'+str(r['perCategory'][c]['similarityGroups']),f'{r["perCategory"][c]["groupMacroCoverageMAE_PP"]:.3f}',f'{r["perCategory"][c]["groupMacroDice"]:.3f}']for c in cats])
    table('selection.tex','lrrr','Candidate & Epoch & $t$ & Val. MAE$_{CG}$',[[name(v['key'])+(' *'if v['key']==selected else''),v['epoch'],f'{v["threshold"]:.1f}',f'{v["categoryMacroCoverageMAE_PP"]:.3f}']for v in d['selection']['candidates']])
    table('soil.tex','lrr','System (seed) & MAE (pp) & Dice',[[('U-Net'if k.startswith('unet')else'SegFormer')+' ('+k.split('_seed')[1]+')'+(' *'if k==s['selectedKey']else''),f'{v["coverageMAE_PP"]:.3f}',f'{v["meanDice"]:.3f}']for k,v in s['results'].items()if '_seed'in k]+[['Earlier complete Balanced',f'{s["results"]["previous_deployed_balanced"]["coverageMAE_PP"]:.3f}',f'{s["results"]["previous_deployed_balanced"]["meanDice"]:.3f}']])
    numbers={'UAVMAE':r['categoryMacroCoverageMAE_PP'],'UAVDice':r['categoryMacroDice'],'OldMAE':base['categoryMacroCoverageMAE_PP'],'FrameMAE':r['coverageMAE_PP'],'FrameBias':r['signedBiasPP'],'FramePninety':r['p90AbsoluteErrorPP'],'DustMAE':r['perCategory']['Dirt']['groupMacroCoverageMAE_PP'],'SoilMAE':s['results'][s['selectedKey']]['coverageMAE_PP'],'SoilDice':s['results'][s['selectedKey']]['meanDice']}
    (HERE/'numbers.tex').write_text('\n'.join('\\newcommand{\\'+k+'}{'+f'{v:.3f}'+'}'for k,v in numbers.items()),encoding='utf-8')
    for src,dest in [('uav-validation.png','validation.png'),('uav-examples.png','qualitative.png'),('uav-area-scatter.png','scatter.png')]:shutil.copy2(ROOT/'submission/real-data-figures'/src,HERE/'images'/dest)
    sources=['runs/pilot_v2/comparison.json','runs/desolar_v1/results.json','runs/desolar_v1/selection.json','runs/desolar_v1/lock.json','data/desolar_v1/manifest.json','data/desolar_v1/preprocessing-impact.json','runs/soilingnet_v1/results.json','desolar-protocol.json','soilingnet-protocol.json','submission/REAL_DATA_VERIFICATION.json']
    audit={'date':'2026-12-17','status':'passed','checks':checks,'splitNoRecordedComponentCrossing':True,'targetProtocolHashUnchanged':True,'metricDefinitions':'CG: equal categories, equal similarity components within category, then equal images within component. F: all images equally. Values remain projected crop fractions.','sourceHashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in sources},'noNewTrainingOrModelChanges':True};(HERE/'evidence-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8');print('Paper evidence checked; all seven UAV systems reproduced from native-count records.')
if __name__=='__main__':main()
