"""EXP015: frozen failure state -> guarded training weights -> one final head.

Mechanism adaptations, not full LfF/CAPMix/IMPACT reproduction. Only the final
MLP/scaler is used by predict(). Head influence concerns normal-reference BCE,
not physical realism or thresholded field false alarms.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

from kamp.data_audit import canonicalize, SIGNALS
from kamp.exp004_failure_readout import ModelB
from kamp.features import FEATURE_COLS
from kamp.prefix_models import PrefixMLP, bce_logits
from kamp.prefix_study import NS, array_features
from kamp.synth.prefix_scenarios import _normal_parents
from kamp.paper_code import paired_mixup,source_hessian,static_source_ratio

HEAD_MODES=('SYN-HOFF','SYN-HCAP','SYN-HFAIL','SYN-HINF',
            'SYN-HSEQ','SYN-HSHUFF','SYN-HMORE')
RIDGE=.001
CELL=['family','severity','sign','onset','mixup_depth']


def load_models(path,frames,fit_range=(0,219)):
    data=json.loads(Path(path).read_text()); models={}
    for key,fs in data.items():
        mode,seed=key.rsplit('.s',1); seed=int(seed)
        models[(mode,seed)]={}
        for sn,item in fs.items():
            model=PrefixMLP(seed=seed)
            model.params=[np.asarray(p,float) for p in item['weights']]
            bias=None
            if item.get('bias_weights') is not None:
                bias=PrefixMLP(seed=seed+10000)
                bias.params=[np.asarray(p,float) for p in item['bias_weights']]
            models[(mode,seed)][int(sn)]={'model':model,'bias':bias,
                'mu':np.array(item['mu']),'sd':np.array(item['sd'])}
    models[('B-MATCHED',0)]={n:ModelB(f.loc[f.burst.between(*fit_range)&f.evaluable,
                                          FEATURE_COLS].to_numpy(float)) for n,f in frames.items()}
    return models


def head_features(fit,X):
    h=fit['model'].forward((X-fit['mu'])/fit['sd'])[1]
    return np.column_stack([h,np.ones(len(h))])


def head_objective(theta,A,y,w,ridge=RIDGE):
    return float(w@bce_logits(A@theta,y)+.5*ridge*(theta@theta))


def solve_head(A,y,w,ridge=RIDGE,max_iter=60,tol=1e-8):
    theta=np.zeros(A.shape[1]); converged=False
    for iteration in range(max_iter):
        p=expit(A@theta)
        g=A.T@(w*(p-y))+ridge*theta
        H=A.T@((w*p*(1-p))[:,None]*A)+ridge*np.eye(A.shape[1])
        if np.linalg.norm(g)<tol:
            converged=True;break
        direction=np.linalg.solve(H,g)
        initial=head_objective(theta,A,y,w,ridge)
        rate=1.
        while head_objective(theta-rate*direction,A,y,w,ridge)>initial-1e-4*rate*(g@direction):
            rate*=.5
            if rate<2**-30:raise RuntimeError('Newton line search failed')
        theta-=rate*direction
    p=expit(A@theta)
    g=A.T@(w*(p-y))+ridge*theta
    H=A.T@((w*p*(1-p))[:,None]*A)+ridge*np.eye(A.shape[1])
    converged=converged or np.linalg.norm(g)<tol
    if not converged:raise RuntimeError(f'convex head failed convergence: {np.linalg.norm(g)}')
    return theta,H,{'iterations':iteration+1,'gradient_norm':float(np.linalg.norm(g)),
                    'objective':head_objective(theta,A,y,w,ridge),
                    'min_hessian_eigenvalue':float(np.linalg.eigvalsh(H).min())}


def normal_influence(theta,H,A,y,reference_A):
    gref=reference_A.T@expit(reference_A@theta)/len(reference_A)
    individual=(expit(A@theta)-y)[:,None]*A
    return -(individual@np.linalg.solve(H,gref))


def canonical_mixture(parent,child):
    shape=child.shape
    mixed,_=paired_mixup(child,parent)
    frame=pd.DataFrame(mixed.reshape(-1,3),columns=SIGNALS)
    return canonicalize(frame)[SIGNALS].to_numpy().reshape(shape)


def prepared_positives(fit,bias_fit,meta,values,n):
    """Parent pairing and visibility affect training; never enter inference X."""
    keep=meta.card_id.str.startswith(('SC-P01','SC-P02')).to_numpy()
    m=meta.loc[keep].reset_index(drop=True);child=values[keep]
    parents,_=_normal_parents(set(m.parent_burst.astype(int)))
    parent=np.stack([parents[int(b)]['signals'] for b in m.parent_burst])
    mixture=canonical_mixture(parent,child)
    visible=np.any(child[:,:n]!=parent[:,:n],axis=(1,2))
    mix_visible=np.any(mixture[:,:n]!=parent[:,:n],axis=(1,2))
    X1=array_features(child,n);X0=array_features(parent,n);Xm=array_features(mixture,n)
    A1=head_features(fit,X1);A0=head_features(fit,X0);Am=head_features(fit,Xm)
    latent,_=paired_mixup(A1,A0)
    A=np.concatenate([A1,Am,latent])
    y=np.r_[np.ones(len(m)),np.full(len(m)*2,.5)]
    vis=np.r_[visible,mix_visible,visible]
    mm=pd.concat([m.assign(mixup_depth=d) for d in ('unmixed','input','latent')],ignore_index=True)
    mm['visible']=vis;mm['target']=y
    teacher=bias_fit['bias']
    if teacher is None:raise ValueError('GCE state required only during construction')
    def th(X):return teacher.forward((X-bias_fit['mu'])/bias_fit['sd'])
    z1,h1=th(X1);z0,h0=th(X0);zm,_=th(Xm)
    hl,_=paired_mixup(h1,h0)
    zl=hl@teacher.params[2]+teacher.params[3]
    teacher_loss=bce_logits(np.r_[z1,zm,zl],y)
    base=vis.astype(float)/(6*len(m))
    return A,y,base,mm,teacher_loss


def factors_for_cells(meta,difficulty,influence,seed,base):
    out={mode:np.ones(len(meta)) for mode in ('SYN-HFAIL','SYN-HINF','SYN-HSEQ','SYN-HSHUFF')}
    rd=np.full(len(meta),np.nan);ri=rd.copy();guard=np.zeros(len(meta),bool)
    rows=[];rng=np.random.default_rng(seed+9000)
    for key,g in meta[meta.visible].groupby(CELL,sort=True):
        ix=g.index.to_numpy();k=len(ix)
        rank=lambda x:(pd.Series(x).rank(method='average').to_numpy()-1)/(k-1) if k>1 else np.array([.5])
        d=rank(difficulty[ix]);i=rank(influence[ix]);rd[ix]=d;ri[ix]=i
        factors={'SYN-HFAIL':.5+d,'SYN-HINF':1-.5*i,
                 'SYN-HSEQ':(1+.5*d*(influence[ix]<=0))*(1-.5*i)}
        factors={name:f/f.mean() for name,f in factors.items()}
        risk_before=float(np.sum(base[ix]*(factors['SYN-HSEQ']-1)*influence[ix]))
        if risk_before>1e-12:
            factors['SYN-HSEQ']=np.ones(k);guard[ix]=True
        risk_after=float(np.sum(base[ix]*(factors['SYN-HSEQ']-1)*influence[ix]))
        if risk_after>1e-12:raise AssertionError('signed risk guard failed')
        factors['SYN-HSHUFF']=rng.permutation(factors['SYN-HSEQ'])
        for name,f in factors.items():
            if not np.isclose(np.sum(base[ix]*f),np.sum(base[ix]),rtol=1e-12,atol=1e-14):
                raise AssertionError('scenario-cell positive mass changed')
            out[name][ix]=f
        rows.append(dict(zip(CELL,key),visible_rows=k,guard_fallback=bool(guard[ix].any()),
                         predicted_risk_delta_before=risk_before,predicted_risk_delta_after=risk_after))
    return out,rd,ri,guard,pd.DataFrame(rows)


def with_head(fit,theta):
    final=copy.deepcopy(fit)
    final['model'].params[2]=theta[:-1].copy();final['model'].params[3]=np.array(theta[-1])
    final['bias']=None
    return final


def train_sequential(base_models,frames,meta,values,fit_range=(0,219),reference_range=(220,285),seeds=(0,1,2),encoder_mode='SYN-OVCE',teacher_mode='SYN-OLFF'):
    models={};audits=[];convergence=[];cells=[]
    for seed in seeds:
        for n in NS:
            fit=base_models[(encoder_mode,seed)][n]
            bias=base_models[(teacher_mode,seed)][n]
            f=frames[n]
            normal=f.loc[f.burst.between(*fit_range)&f.evaluable,FEATURE_COLS].to_numpy(float)
            reference=f.loc[f.burst.between(*reference_range)&f.evaluable,FEATURE_COLS].to_numpy(float)
            A0=head_features(fit,normal);Ar=head_features(fit,reference)
            Ap,yp,wp,pm,lb=prepared_positives(fit,bias,meta,values,n)
            A=np.concatenate([A0,Ap]);y=np.r_[np.zeros(len(A0)),yp]
            w=np.r_[np.full(len(A0),.5/len(A0)),wp]
            uniform,H,diag=solve_head(A,y,w)
            official_H=source_hessian(uniform,A,y,w,RIDGE)
            if not np.allclose(H,official_H,rtol=1e-10,atol=1e-12):raise AssertionError('official HVP disagrees with head Hessian')
            H=official_H
            inf=normal_influence(uniform,H,Ap,yp,Ar)
            difficulty=static_source_ratio(lb,bce_logits(Ap@uniform,yp))
            factors,rd,ri,guard,cg=factors_for_cells(pm,difficulty,inf,seed,wp)
            pm=pm[['case_id','parent_id']+CELL+['visible','target']].copy()
            pm['detector_seed']=seed;pm['prefix']=n;pm['base_mass']=wp
            pm['teacher_loss']=lb;pm['relative_difficulty']=difficulty
            pm['normal_risk_influence']=inf;pm['difficulty_rank']=rd;pm['influence_rank']=ri
            pm['guard_fallback']=guard
            for name,fac in factors.items():pm[name+'_factor']=fac
            audits.append(pm);cg['seed']=seed;cg['prefix']=n;cells.append(cg)
            for mode in HEAD_MODES:
                print(f'head {mode} seed={seed} n={n}',flush=True)
                aa,yy,ww=A,y,w.copy()
                if mode=='SYN-HOFF':
                    k=len(Ap)//3
                    aa=np.concatenate([A0,Ap[:k]]);yy=np.r_[np.zeros(len(A0)),np.ones(k)]
                    ww=np.r_[w[:len(A0)],wp[:k]*3]
                elif mode in factors:ww[len(A0):]*=factors[mode]
                elif mode=='SYN-HMORE':
                    aa=np.concatenate([A0,Ar,Ap]);yy=np.r_[np.zeros(len(A0)+len(Ar)),yp]
                    ww=np.r_[np.full(len(A0)+len(Ar),.5/(len(A0)+len(Ar))),wp]
                if mode=='SYN-HCAP':theta,info=uniform,diag
                else:theta,_,info=solve_head(aa,yy,ww)
                models.setdefault((mode,seed),{})[n]=with_head(fit,theta)
                reference_bce=float(bce_logits(Ar@theta,np.zeros(len(Ar))).mean())
                uniform_reference_bce=float(bce_logits(Ar@uniform,np.zeros(len(Ar))).mean())
                convergence.append(dict(detector=mode,seed=seed,prefix=n,normal_parents=len(A0),
                    reference_normal_parents=len(Ar),positive_mass=float(ww[len(A0):].sum()) if mode!='SYN-HMORE' else float(wp.sum()),
                    fit_start=fit_range[0],fit_end=fit_range[1],reference_start=reference_range[0],reference_end=reference_range[1],
                    reference_bce=reference_bce,uniform_reference_bce=uniform_reference_bce,
                    delta_reference_bce=reference_bce-uniform_reference_bce,**info))
    return models,pd.concat(audits,ignore_index=True),pd.concat(cells,ignore_index=True),pd.DataFrame(convergence)
