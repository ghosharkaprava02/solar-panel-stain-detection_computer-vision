"""Optional UAV research profile; only validation-eligible completed runs load."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def uav_evidence():
    path=ROOT/'runs/desolar_v1/results.json'
    if not path.exists():return None
    result=json.loads(path.read_text());selection=result['selection']
    fields=['n','meanDice','meanIoU','coverageMAE_PP','signedBiasPP','p90AbsoluteErrorPP','categoryMacroCoverageMAE_PP','categoryMacroDice','primaryWeighting','testOrValidationGroups','perCategory','positiveReferenceOnly','cleanReferenceOnly','coverageMAE_clusterBootstrap']
    return {'status':result['status'],'available':bool(selection['targetResearchProfileEligible']and selection['selected']),'counts':result['counts'],'selectedKey':result['selectedKey'],'selection':selection,'results':{k:{field:v[field]for field in fields if field in v}for k,v in result['results'].items()},'scope':result['scope'],'limits':result['limits'],'source':'https://github.com/UARK-AICV/SolarFormerPlusPlus'}

def load_uav_bundle():
    import torch
    from models import build
    evidence=uav_evidence()
    if not evidence or evidence['status']!='complete' or not evidence['available']:raise ValueError('The UAV research profile is unavailable until training and held-out evaluation are complete and its target-validation guard passes.')
    selected=evidence['selection']['selected'];checkpoint=ROOT/selected['checkpoint']
    with checkpoint.open('rb')as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
    if sha!=selected['checkpointSha256']:raise RuntimeError('UAV checkpoint checksum differs from the validation selection record.')
    torch.set_num_threads(4);model=build(selected['model'],False);model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True));model.eval()
    model.study_profile='uav_area_study';model.study_detection_profile='uav';model.study_input_size=selected['inputSize'];model.study_pixel_classifier=None;model.study_photometric_weight=0.;model.study_screening=None
    model.study_scope='Target-specific real UAV panel-crop research profile. Validation-selected on grouped De-Solar author-mask crops; this does not establish accuracy on arbitrary full scenes or unseen installations. Dirt, droppings, leaves, branches and paper count as visible cleaning obstructions.'
    model.study_validation_selection={'run':'desolar_v1','key':selected['key'],'objective':selected['objective'],'defaultPromotionAccepted':evidence['selection']['acceptedForDefault'],'activationChecks':evidence['selection']['activationChecks']}
    return model,selected['model'],selected['threshold'],sha
