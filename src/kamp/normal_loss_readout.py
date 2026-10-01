"""Loss-first diagnostics requested after EXP015's original primary read.

No fitting, calibration changes, candidate selection, or field-probability claim.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.special import expit
from kamp.g4_g5_run import OUT
from kamp.prefix_study import raw_frames,NS
from kamp.prefix_sequential import load_models,HEAD_MODES
from kamp.features import FEATURE_COLS

def summarize(out,scope,model_out=None,evaluation_range=None):
    from kamp.artifact_storage import restore_file
    prediction_file=Path(out)/'predictions.csv.gz'
    if Path(str(prediction_file)+'.parts/manifest.json').exists():restore_file(prediction_file)
    model_out=Path(model_out or out)
    contract=json.loads((model_out/'scope.json').read_text())
    bounds=evaluation_range or contract['evaluation']
    _,frames=raw_frames()
    models=load_models(model_out/'models.json',frames,fit_range=tuple(contract['fit']))
    required=['SYN-OCE','SYN-OVCE','SYN-OLFF']+list(HEAD_MODES)
    if {(mode,s) for mode,s in models if mode!='B-MATCHED'}!={(m,s) for m in required for s in (0,1,2)}:
        raise ValueError('missing required fixed source model states')
    common={n:f[f.burst.between(*bounds)&f.evaluable] for n,f in frames.items()}
    all_ids=set(frames[4].loc[frames[4].burst.between(*bounds),'burst_id'])
    ids=pd.concat([f[['burst_id']].rename(columns={'burst_id':'case_id'}).assign(scope=scope,prefix=n)
                   for n,f in common.items()],ignore_index=True)
    ids.to_csv(Path(out)/'normal_loss_common_ids.csv',index=False)
    cols=['detector','seed','case_id','family','prefix','budget','probability','alarm','abstain','label']
    normal=[]
    for chunk in pd.read_csv(Path(out)/'predictions.csv.gz',usecols=cols,chunksize=100000):
        normal.append(chunk[chunk.family.eq('normal')])
    p=pd.concat(normal,ignore_index=True);rows=[]
    expected={(f'{m}.s{s}',s,n,b) for m in required for s in (0,1,2) for n in NS for b in (1,6)}
    seen=set(p.loc[p.detector.ne('B-MATCHED.s0'),['detector','seed','prefix','budget']].itertuples(index=False,name=None))
    if seen!=expected:raise ValueError('missing or extra normal loss model/seed/prefix/budget grid')
    for (detector,seed,n,budget),g in p.groupby(['detector','seed','prefix','budget']):
        if detector=='B-MATCHED.s0':continue  # diagnostic score has no probability target
        prob=g.probability.to_numpy(float);ok=np.isfinite(prob)
        if set(g.case_id)!=all_ids or not g.label.eq(0).all():
            raise ValueError('normal evaluation cohort changed')
        if not ok.any():raise ValueError('all source probabilities undefined; cannot drop this cohort')
        if ((prob[ok]<0)|(prob[ok]>1)).any():raise ValueError('not a probability output')
        f=common[n]
        if set(g.loc[ok,'case_id'])!=set(f.burst_id) or g.case_id.duplicated().any():
            raise ValueError('normal loss requires shared causal-prefix IDs')
        mode,s=detector.rsplit('.s',1);fit=models[(mode,int(s))][n]
        X=(f[FEATURE_COLS].to_numpy(float)-fit['mu'])/fit['sd']
        z,_=fit['model'].forward(X)
        if not np.isfinite(z).all():raise ValueError('nonfinite logit; never selectively drop high loss')
        aligned=g.set_index('case_id').loc[f.burst_id,'probability'].to_numpy(float)
        stable_p=expit(z)
        if not np.allclose(stable_p,aligned,rtol=1e-10,atol=1e-12):
            raise ValueError('saved logits do not reproduce published normal probabilities')
        loss=np.logaddexp(0,z)  # stable BCE at y=0; no probability clipping
        rows.append(dict(scope=scope,detector=detector,seed=seed,prefix=n,budget=budget,
            normal_parents=len(g),loss_parents=int(ok.sum()),undefined_probability=int((~ok).sum()),
            normal_BCE=float(loss.mean()),normal_Brier=float(np.mean(stable_p**2)),
            alarms=int(g.alarm.sum()),abstentions=int(g.abstain.sum()),
            status='post_observation_user_priority; synthetic_objective_probability'))
    return pd.DataFrame(rows)

def run():
    paths=[('primary',OUT),('forward',OUT/'controls'/'forward'),('reverse',OUT/'controls'/'reverse')]
    table=pd.concat([summarize(p,s) for s,p in paths],ignore_index=True)
    table.to_csv(OUT/'normal_loss_priority.csv',index=False,float_format='%.12g')
    table['mode']=table.detector.str.replace(r'\.s[0-9]+$','',regex=True)
    means=table.groupby(['scope','mode','prefix','budget']).agg(
        normal_BCE_mean=('normal_BCE','mean'),normal_BCE_sd=('normal_BCE','std'),
        normal_Brier_mean=('normal_Brier','mean'),normal_Brier_sd=('normal_Brier','std'),
        alarms_mean=('alarms','mean'),alarms_sd=('alarms','std'),
        loss_parents=('loss_parents','first'),normal_parents=('normal_parents','first')).reset_index()
    means.to_csv(OUT/'normal_loss_priority_summary.csv',index=False,float_format='%.12g')
    return means

if __name__=='__main__':print(run().query('prefix==4 and budget==1').to_string(index=False))
