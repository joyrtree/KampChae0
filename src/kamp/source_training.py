"""Official LfF loss/EMA/network forward reused on a declared KAMP adapter.

Original image input layers are replaced by 15->16 tanh for matched causal v_n;
the source /255 transform is removed for standardized floating-point inputs.
Original GCE and EMA/class-normalization statements execute unchanged.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import torch
from torch import nn

from kamp.features import FEATURE_COLS
from kamp.exp004_failure_readout import ModelB
from kamp.prefix_models import PrefixMLP
from kamp.prefix_study import NS,array_features
from kamp.paper_code import prepare_sources,upstream_mlp,gce_class,ema_class,source_loss_weights

SOURCE_MODES=('SYN-OCE','SYN-OVCE','SYN-OLFF')


def to_prefix(model,mu,sd,bias=None):
    m=PrefixMLP()
    m.params=[model.feature[0].weight.detach().numpy().T.copy(),
              model.feature[0].bias.detach().numpy().copy(),
              (model.classifier.weight[1]-model.classifier.weight[0]).detach().numpy().copy(),
              (model.classifier.bias[1]-model.classifier.bias[0]).detach().numpy().copy()]
    return {'model':m,'bias':bias,'mu':mu,'sd':sd}


def train_source_models(frames,meta,values,fit_range=(0,219),seeds=(0,1,2),epochs=120):
    prepare_sources();torch.set_num_threads(1)
    models={};history=[]
    keep=meta.card_id.str.startswith(('SC-P01','SC-P02')).to_numpy()
    pm=meta.loc[keep];pv=values[keep]
    cls_gce=gce_class();cls_ema=ema_class();upstream_weights=source_loss_weights()
    for n in NS:
        f=frames[n];X0=f.loc[f.burst.between(*fit_range)&f.evaluable,FEATURE_COLS].to_numpy(float)
        X1=array_features(pv,n);visible=pm[f'visible_n{n}'].to_numpy(bool)
        mu=X0.mean(0);sd=np.maximum(X0.std(0,ddof=1),1e-8)
        data=torch.from_numpy(np.concatenate([(X0-mu)/sd,(X1-mu)/sd]))
        labels=torch.cat([torch.zeros(len(X0),dtype=torch.long),torch.ones(len(X1),dtype=torch.long)])
        models.setdefault(('B-MATCHED',0),{})[n]=ModelB(X0)
        for seed in seeds:
            teacher=upstream_mlp(seed+10000)
            learners={mode:upstream_mlp(seed) for mode in SOURCE_MODES}
            all_models={'teacher':teacher,**learners}
            optim={name:torch.optim.Adam(m.parameters(),lr=.003,weight_decay=.0001) for name,m in all_models.items()}
            gce=cls_gce();ce=nn.CrossEntropyLoss(reduction='none')
            eb=cls_ema(labels,alpha=.7);ed=cls_ema(labels,alpha=.7)
            rng=np.random.default_rng(seed+100);batches=int(np.ceil(len(X1)/64))
            for epoch in range(epochs):
                mass=np.zeros(2)
                for _ in range(batches):
                    i0=rng.integers(0,len(X0),64);i1=rng.integers(0,len(X1),64)
                    ix=torch.from_numpy(np.r_[i0,len(X0)+i1]);X=data[ix];y=labels[ix]
                    zb=teacher(X);zd=learners['SYN-OLFF'](X)
                    # Original EMA stores float32 regardless of network dtype.
                    # Preserve the original class; make this boundary explicit.
                    lb=ce(zb,y).detach().cpu().to(eb.parameter.dtype)
                    ld=ce(zd,y).detach().cpu().to(ed.parameter.dtype)
                    weight=upstream_weights(eb,ed,lb,ld,ix,y,2).double()
                    mass+=[float(weight[:64].sum()),float(weight[64:].sum())]
                    losses={'teacher':gce(zb,y).mean(),'SYN-OLFF':(ce(zd,y)*weight).mean()}
                    for mode in ('SYN-OCE','SYN-OVCE'):
                        loss=ce(learners[mode](X),y)
                        if mode=='SYN-OVCE':
                            mask=torch.from_numpy(np.r_[np.ones(64),visible[i1].astype(float)])
                            loss=loss*mask
                        losses[mode]=loss.mean()
                    for name,loss in losses.items():
                        optim[name].zero_grad();loss.backward();optim[name].step()
                if epoch in (0,29,59,119) or epoch==epochs-1:
                    with torch.no_grad():
                        for mode,m in all_models.items():
                            p=m(data).softmax(1)[:,1].numpy()
                            history.append(dict(detector=mode,seed=seed,prefix=n,epoch=epoch+1,
                                normal_mean_probability=float(p[:len(X0)].mean()),
                                positive_mean_probability=float(p[len(X0):].mean()),
                                olff_negative_weight_mass=float(mass[0]),olff_positive_weight_mass=float(mass[1])))
                    print(f'official-source fit seed={seed} n={n} epoch={epoch+1}',flush=True)
            teacher_np=to_prefix(teacher,mu,sd)['model']
            for mode,m in learners.items():
                fit=to_prefix(m,mu,sd,teacher_np if mode=='SYN-OLFF' else None)
                # Independent implementation bridge check uses every fit row.
                with torch.no_grad():expected=m(data).softmax(1)[:,1].numpy()
                actual=fit['model'].probability(data.numpy())
                if not np.allclose(actual,expected,rtol=1e-10,atol=1e-12):raise AssertionError('source-to-inference bridge differs')
                models.setdefault((mode,seed),{})[n]=fit
    return models,pd.DataFrame(history)
