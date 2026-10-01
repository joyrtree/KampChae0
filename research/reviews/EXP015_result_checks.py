"""Independent development audit. No model fitting or optimization.

Reads predictions in chunks, retains compact per-model arrays, replays saved
weights, and writes only research/reviews. Never scores locked/report parents.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import numpy as np
import pandas as pd
from scipy.special import expit
from kamp.data_audit import ROOT, SIGNALS, CURRENT_QUANTUM
from kamp.features import FEATURE_COLS
from kamp.prefix_study import raw_frames

NS=(2,3,4)
HEADS=('SYN-HOFF','SYN-HCAP','SYN-HFAIL','SYN-HINF','SYN-HSEQ','SYN-HSHUFF','SYN-HMORE')
MODES=('SYN-OCE','SYN-OVCE','SYN-OLFF')+HEADS
CELL=['family','severity','sign','onset','mixup_depth']

def close(a,b,**kw):
    np.testing.assert_allclose(a,b,rtol=1e-10,atol=1e-12,**kw)

def feature(x,n):
    x=x[:,:n]
    return np.concatenate([np.column_stack((x[:,:,c].mean(1),x[:,:,c].std(1,ddof=1),
        x[:,:,c].min(1),x[:,:,c].max(1),np.abs(np.diff(x[:,:,c],axis=1)).mean(1))) for c in range(3)],axis=1)

def canon(x):
    x=x.copy();x[:,:,:2]=np.round(x[:,:,:2],4)
    x[:,:,2]=np.round(x[:,:,2]/CURRENT_QUANTUM)*CURRENT_QUANTUM
    return x

def signals(meta,parents,scales):
    parent=np.stack([parents[p] for p in meta.parent_id]);child=parent.copy()
    for i,r in enumerate(meta.itertuples()):
        if r.family=='all_channel_gain':child[i]*=1.02
        elif r.family=='AI0_localized_sample3_shift':child[i,2,0]+=r.sign*r.severity*scales[0]
        else:
            c={'AI2_constant_shift':2,'AI1_constant_shift':1}[r.family]
            child[i,r.onset-1:,c]+=r.sign*r.severity*scales[c]
    return parent,canon(child)

def forward(fit,X,teacher=False):
    w=[np.asarray(a) for a in fit['bias_weights' if teacher else 'weights']]
    h=np.tanh(((X-fit['mu'])/fit['sd'])@w[0]+w[1])
    return h@w[2]+w[3],h

def head(fit):return np.r_[fit['weights'][2],fit['weights'][3]]

def read_predictions(path,contract,models):
    metadata=['parent_id','family','severity','label','onset','evidence']
    values=['alarm','score','probability','first_alarm_prefix','abstain','prefix_visible']
    use=['case_id','detector','seed','prefix','budget','role','policy','config_hash','threshold_source']+metadata+values
    pieces={};base=None;total=0
    for chunk in pd.read_csv(path,usecols=use,chunksize=25000):
        total+=len(chunk)
        assert chunk.role.eq('development').all() and chunk.policy.eq('sequential').all()
        assert chunk.config_hash.eq(contract['config_hash']).all()
        assert chunk.threshold_source.eq(f"normal_{contract['threshold'][0]}_{contract['threshold'][1]}").all()
        if base is None:
            base=chunk[chunk.detector.eq('B-MATCHED.s0')&chunk.prefix.eq(2)&chunk.budget.eq(1)][['case_id']+metadata].set_index('case_id')
            assert len(base)>0 and not base.index.duplicated().any()
        for key,g in chunk.groupby(['detector','seed','prefix','budget']):
            detector,seed,n,budget=key
            assert int(detector.rsplit('.s',1)[1])==seed
            g=g.set_index('case_id')
            assert set(g.index)<=set(base.index)
            assert g[metadata].equals(base.loc[g.index,metadata])
            pieces.setdefault(key,[]).append(g[values])
    expected={(d,int(d.rsplit('.s',1)[1]),n,b) for d in list(models)+['B-MATCHED.s0'] for n in NS for b in (1,6)}
    assert set(pieces)==expected
    groups={k:pd.concat(v).reindex(base.index) for k,v in pieces.items()}
    for k,v in pieces.items():
        ids=pd.concat(v).index
        assert len(ids)==len(base) and set(ids)==set(base.index) and not ids.duplicated().any(),k
    return base,groups,total

def setup(name):
    out=ROOT/'results/g4/sequential_v3'
    if name!='primary':out=out/'controls'/name
    assert (out/'runtime.json').exists(),'scope incomplete'
    contract=json.loads((out/'scope.json').read_text())
    models=json.loads((out/'models.json').read_text())
    assert set(models)=={f'{m}.s{s}' for m in MODES for s in (0,1,2)}
    assert contract['config_hash']==hashlib.sha256((ROOT/'configs/prefix_sequential_v2.json').read_bytes()).hexdigest()
    base,groups,total=read_predictions(out/'predictions.csv.gz',contract,models)
    samples,frames=raw_frames('normal')
    allowed=set().union(*(set(range(contract[k][0],contract[k][1]+1)) for k in ('fit','reference','threshold','evaluation')))
    assert max(allowed)<=411
    samples=samples[samples.burst.isin(allowed)]
    frames={n:f[f.burst.isin(allowed)].copy() for n,f in frames.items()}
    parents={f'N{b:03d}':g[SIGNALS].to_numpy()[:4] for b,g in samples.groupby('burst') if len(g)>=4}
    params=json.loads((ROOT/'data/generated/prefix_v1/scenario_manifest.json' if name=='primary' else out/'generator_parameters.json').read_text())
    fit_ids=set(frames[4].loc[frames[4].burst.between(*contract['fit'])&frames[4].evaluable,'burst_id'])
    assert set(params['parameter_fit_parent_ids'])==fit_ids
    scales=np.array([params['injection_scales'][c] for c in SIGNALS])
    close(scales,np.stack([parents[p].mean(0) for p in sorted(fit_ids)]).std(0,ddof=1))
    normal=base[base.family.eq('normal')]
    actual=set(frames[4].loc[frames[4].burst.between(*contract['evaluation']),'burst_id'])
    assert set(normal.index)==actual and normal.label.eq(0).all()
    meta=base[base.family.ne('normal')].reset_index()
    meta['sign']=meta.case_id.map(lambda s:-1 if '.minus.' in s else 1 if '.plus.' in s else int(re.search(r'\.sign(-?\d+)\.',s).group(1)) if '.sign' in s else 0)
    eligible=actual&set(parents)
    expected={(p,f,s,sign,onset) for p in eligible for f in ('AI1_constant_shift','AI2_constant_shift') for s in (.25,.5,1.,2.) for sign in (-1,1) for onset in (1,3)}
    expected|={(p,'AI0_localized_sample3_shift',s,sign,3) for p in eligible for s in (.25,.5,1.,2.) for sign in (-1,1)}
    expected|={(p,'all_channel_gain',.02,0,1) for p in eligible}
    got=list(meta[['parent_id','family','severity','sign','onset']].itertuples(index=False,name=None))
    assert len(got)==len(set(got)) and set(got)==expected
    assert meta.label.eq(meta.family.ne('all_channel_gain').astype(int)).all()
    return out,contract,models,base,groups,frames,parents,scales,meta,fit_ids,total
