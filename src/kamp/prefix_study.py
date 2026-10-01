"""Bounded parent-separated prefix study; explicit development/final phases.

Paper adaptations and original B share causal v_n inputs and threshold code.
No raw or historical result file is written by this module.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd
from kamp.data_audit import ROOT,SIGNALS
from kamp.features import FEATURE_COLS,load_canonical_bursts,load_manifest,v_n_for_recording
from kamp.exp004_failure_readout import ModelB,policy_alarm
from kamp.exp003b_r2_table_revised import fit_policy_amended
from kamp.prefix_models import train_prefix,predict

NS=(2,3,4)
MODES=('SYN-CE','SYN-LR','SYN-LFF','SYN-VCE','SYN-VLFF')
OUT=ROOT/'results'/'g4'/'prefix_v1'
CONFIG=ROOT/'configs'/'prefix_study_v1.json'
CONFIG_HASH=hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def array_features(values,n):
    x=values[:,:n,:]
    parts=[np.column_stack([x[:,:,j].mean(1),x[:,:,j].std(1,ddof=1),
                            x[:,:,j].min(1),x[:,:,j].max(1),
                            np.abs(np.diff(x[:,:,j],axis=1)).mean(1)]) for j in range(3)]
    return np.concatenate(parts,axis=1)


def normalize_metadata(meta):
    out=meta.copy()
    out['role']=out.role.replace({'train':'training','dev':'development'})
    out['label']=out.generated_label.astype(int)
    # In-memory chronological controls omit these descriptive fields.
    # Recover them from the frozen card, never treat Track A as a fault.
    from kamp.synth.prefix_scenarios import frozen_config
    specs=frozen_config()['scenarios']
    for field in ('evidence_class','lane','control_role'):
        declared=out.card_id.map({card:spec[field] for card,spec in specs.items()})
        if declared.isna().any():raise ValueError('unknown synthetic card metadata')
        if field not in out:out[field]=declared
        elif not out[field].eq(declared).all():raise ValueError('metadata disagrees with frozen card: '+field)
    out['evidence']=out.evidence_class
    for n in NS:
        out[f'visible_n{n}']=out[f'prefix_visible_n{n}'].astype(bool)
    return out


def raw_frames(recording='normal'):
    samples=load_canonical_bursts(recording)
    man=load_manifest();man=man[man.recording==recording]
    frames={n:man.merge(v_n_for_recording(samples,n),on=['recording','burst'],validate='one_to_one') for n in NS}
    return samples,frames


def wide_metadata(frames):
    f=frames[4]
    return pd.DataFrame({'parent_id':f.burst_id,'case_id':f.burst_id,'burst':f.burst,
                         'evidence':'supplied_real','family':'normal' if (f.label==0).all() else 'abnormal',
                         'severity':0.,'role':'development','label':f.label.to_numpy(),
                         'onset':1,'recording':f.recording})


def score_raw(fits,frames):
    wide=wide_metadata(frames)
    for n in NS:
        f=frames[n];ok=f.evaluable.to_numpy(bool)
        scores=np.full(len(f),np.nan)
        X=f.loc[ok,FEATURE_COLS].to_numpy(float)
        fit=fits[n]
        scores[ok]=fit.score(X) if isinstance(fit,ModelB) else predict(fit,X)
        wide[f'score_n{n}']=scores;wide[f'eval_n{n}']=ok
    return wide


def score_generated(fits,meta,values):
    wide=meta.copy()
    # Normalize generator API fields once; provenance remains outside X.
    if 'label' not in wide: wide['label']=wide['generated_label']
    for n in NS:
        fit=fits[n];X=array_features(values,n)
        wide[f'score_n{n}']=fit.score(X) if isinstance(fit,ModelB) else predict(fit,X)
        wide[f'eval_n{n}']=True
    return wide


def train_models(frames,meta,values,fit_range=(0,219),modes=MODES,seeds=(0,1,2),epochs=120):
    models={};hist=[]
    psel=(meta['family'].isin(['P01','P02'])) if meta['family'].isin(['P01','P02']).any() else (meta['card_id'].str.startswith(('SC-P01','SC-P02')))
    for n in NS:
        f=frames[n];sel=f.burst.between(*fit_range)&f.evaluable
        normal=f.loc[sel,FEATURE_COLS].to_numpy(float)
        positives=array_features(values[psel],n)
        pm=meta.loc[psel]
        if f'visible_n{n}' in pm: visible=pm[f'visible_n{n}'].to_numpy(bool)
        else: raise ValueError('generator must supply finalized-signal visibility')
        mb=ModelB(normal)
        models.setdefault(('B-MATCHED',0),{})[n]=mb
        for seed in seeds:
            for mode in modes:
                print(f'train {mode} seed={seed} n={n} parents={sel.sum()} positive_children={len(positives)}',flush=True)
                fit=train_prefix(normal,positives,visible,seed,mode,epochs=epochs)
                models.setdefault((mode,seed),{})[n]=fit
                for r in fit['history']:hist.append(dict(detector=mode,seed=seed,prefix=n,**r))
    return models,pd.DataFrame(hist)


def long_predictions(wide,thresholds,detector,seed,budget,threshold_source,config_hash=CONFIG_HASH):
    out=[]
    for n in NS:
        p=policy_alarm(wide,thresholds,tuple(k for k in NS if k<=n))
        row=p[['parent_id','case_id','evidence','family','severity','role','label']].copy()
        row['detector']=f'{detector}.s{seed}';row['seed']=seed;row['prefix']=n
        row['budget']=budget;row['policy']='sequential';row['alarm']=p.alarm.astype(int)
        row['score']=p[f'score_n{n}'];row['threshold']=thresholds[n]
        row['first_alarm_prefix']=p.first_alarm_n
        row['abstain']=p.abstained.astype(int)
        row['probability']=p[f'score_n{n}'] if detector.startswith('SYN') else np.nan
        row['probability_target']='detector_specific_training_objective' if detector.startswith('SYN') else 'undefined_diagnostic_B_score'
        row['threshold_source']=threshold_source;row['config_hash']=config_hash
        if 'onset' in p: row['onset']=p.onset
        if f'visible_n{n}' in p: row['prefix_visible']=p[f'visible_n{n}']
        else: row['prefix_visible']=True
        out.append(row)
    return pd.concat(out,ignore_index=True)


def grouped_results(pred):
    keys=['detector','seed','evidence','family','severity','role','prefix','budget','label','onset']
    rows=[]
    for key,g in pred.groupby(keys,dropna=False,sort=True):
        parents=g.groupby('parent_id').alarm.mean()
        r=dict(zip(keys,key));r.update(children=len(g),unique_parents=len(parents),
            alarms=int(g.alarm.sum()),parent_mean_alarm=float(parents.mean()),abstentions=int(g.abstain.sum()))
        pp=g.probability.dropna()
        r['probability_defined']=len(pp)
        r['brier_common_scenario_label']=float(((g.loc[pp.index,'label']-pp)**2).mean()) if len(pp) else np.nan
        r['brier_visible_target']=float(((g.loc[pp.index,'label']*g.loc[pp.index,'prefix_visible']-pp)**2).mean()) if len(pp) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def save_csv_gz(frame,path):
    # Fix gzip timestamp and use stable row order; binary intermediates are regenerable.
    with path.open('wb') as h:
        with gzip.GzipFile(filename='',mode='wb',fileobj=h,mtime=0) as z:
            z.write(frame.to_csv(index=False,float_format='%.12g').encode())


def save_models(models,path):
    d={}
    for (mode,seed),fs in models.items():
        if mode=='B-MATCHED':continue
        d[f'{mode}.s{seed}']={str(n):{'mu':fit['mu'].tolist(),'sd':fit['sd'].tolist(),
            'weights':fit['model'].state(),'bias_weights':fit['bias'].state() if fit['bias'] else None} for n,fit in fs.items()}
    path.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')


def evaluate(models,frames,meta,values,bounds=(352,411),roles=('development',),outdir=OUT,report_range=(220,351),config_hash=CONFIG_HASH):
    outdir.mkdir(parents=True,exist_ok=True)
    thresholds=[];preds=[]
    # Subset BEFORE materializing any candidate score: locked/report are not read.
    allowed_ids=set(range(bounds[0],bounds[1]+1))|set(range(report_range[0],report_range[1]+1))
    allowed_frames={n:f[f.burst.isin(allowed_ids)].copy() for n,f in frames.items()}
    for (mode,seed),fits in models.items():
        raw=score_raw(fits,allowed_frames)
        gen=score_generated(fits,meta,values)
        gen=gen[gen.role.isin(roles)]
        report_raw=raw[raw.burst.between(*report_range)].copy()
        val=raw[raw.burst.between(*bounds)]
        for nominal,b in [(1,int(np.floor(len(val)/120))),(6,int(np.floor(len(val)*6/120)))]:
            fit=fit_policy_amended(val,b,NS);thr=fit['thresholds']
            thresholds.append(dict(detector=mode,seed=seed,nominal_budget=nominal,
                denominator=len(val),achieved=fit['val_alarms'],
                descent_order=fit['descent_order'],shared_q=fit['shared_q'],
                shared_q_val_alarms=fit['shared_q_val_alarms'],
                shared_q_thresholds=json.dumps(fit['shared_q_thresholds'],sort_keys=True),
                ranks_lowered=json.dumps(fit['ranks_lowered'],sort_keys=True),
                **{f'thr_n{n}':thr[n] for n in NS}))
            text=f'normal_{bounds[0]}_{bounds[1]}'
            preds.append(long_predictions(report_raw,thr,mode,seed,nominal,text,config_hash))
            preds.append(long_predictions(gen,thr,mode,seed,nominal,text,config_hash))
    pred=pd.concat(preds,ignore_index=True)
    # Family/onset separate; measurement corruption is never a positive label.
    if pred.duplicated(['detector','case_id','prefix','budget','policy']).any():
        raise AssertionError('duplicate prediction identity')
    results=grouped_results(pred)
    results.to_csv(outdir/'results.csv',index=False,float_format='%.12g')
    pd.DataFrame(thresholds).to_csv(outdir/'thresholds.csv',index=False,float_format='%.12g')
    save_csv_gz(pred,outdir/'predictions.csv.gz')
    return pred,results


def run_development():
    from kamp.synth.prefix_scenarios import load_cases
    meta,values=load_cases(role='train')
    meta=normalize_metadata(meta)
    # Generator returns finalized signals and explicit per-prefix visibility.
    _,frames=raw_frames()
    start=time.time();models,hist=train_models(frames,meta,values)
    md,vd=load_cases(role='dev')
    md=normalize_metadata(md)
    pred,res=evaluate(models,frames,md,vd)
    hist.to_csv(OUT/'training_history.csv',index=False,float_format='%.12g')
    save_models(models,OUT/'models.json')
    (OUT/'runtime.json').write_text(json.dumps({'python':platform.python_version(),
        'numpy':np.__version__,'pandas':pd.__version__,'seconds':time.time()-start,
        'config_hash':CONFIG_HASH,'phase':'development'},indent=2)+'\n')
    print(res[(res.prefix==4)&(res.family=='normal')][['detector','budget','alarms','children']].to_string(index=False),flush=True)
    return models,frames,pred,res


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['development']);args=p.parse_args()
    if args.phase=='development':run_development()

if __name__=='__main__':main()
