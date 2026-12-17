"""Quantify geometry assistance and removed edge deposits without model outputs."""
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data/desolar_v1'

def summarize(rows):
    positive=[r for r in rows if r['sourceStainPixels']>0]
    return {'n':len(rows),'retainedPhotoFractionQuantiles':np.percentile([r['retainedImageFraction']for r in rows],[0,10,50,90,100]).tolist(),'sourcePositiveCases':len(positive),'retainedSourceStainFractionQuantiles':np.percentile([r['retainedStainFraction']for r in positive],[0,10,50,90,100]).tolist()if positive else None,'sourcePositiveButZeroInsideAssessedCrop':sum(r['stainFraction']==0 for r in positive),'referenceCleanAssessedCrops':sum(r['stainFraction']==0 for r in rows),'scope':'A zero inside an assessed subregion does not imply the entire original module is clean; edge deposits can be excluded by the validity-only crop.'}

def main():
    info=json.loads((DATA/'manifest.json').read_text());rows=info['records'];result={'method':'Largest centred aspect-preserving rectangle without ignored author labels. Geometry assistance only; no model output selects a crop.','allTypeSpecificPairs':summarize(rows),'includedTest':summarize([r for r in rows if r['included']and r['split']=='test']),'perTestCategory':{c:summarize([r for r in rows if r['included']and r['split']=='test'and r['category']==c])for c in ['Dirt','Droppings','Branch','Leaves','Paper']}};(DATA/'preprocessing-impact.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
