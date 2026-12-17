"""Explicit experimental rules, separate from physical maintenance outcomes."""
def inspection_policy(coverage_pct,threshold_pct=10.):
    if not 0<=coverage_pct<=100 or not 0<=threshold_pct<=100:raise ValueError('Percentages must be between 0 and 100.')
    return coverage_pct>=threshold_pct

def policy_agreement(items,threshold_pct=10.):
    tp=tn=fp=fn=0
    for item in items:
        reference=inspection_policy(item['referenceCropCoveragePct'],threshold_pct)
        prediction=inspection_policy(item['predictedCropCoveragePct'],threshold_pct)
        if reference and prediction:tp+=1
        elif reference:fn+=1
        elif prediction:fp+=1
        else:tn+=1
    return {'policyThresholdPct':threshold_pct,'tp':tp,'tn':tn,'fp':fp,'fn':fn,'agreement':(tp+tn)/len(items) if items else None,
        'interpretation':'Agreement with a stated crop-coverage rule, not accuracy against real cleaning decisions.'}
