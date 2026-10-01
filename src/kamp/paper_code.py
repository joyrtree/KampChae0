"""Pinned upstream code loading and narrowly recorded KAMP adaptations.

Download originals into a regenerable cache, verify Git blob hashes, extract
only requested AST definitions to avoid legacy application side effects. The
unlicensed upstreams are not rehosted in this project's committed source.
"""
from __future__ import annotations
import ast
import copy
import hashlib
import json
from pathlib import Path
import urllib.request

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from kamp.data_audit import ROOT

CACHE=ROOT/'.cache'/'paper_sources'
MANIFEST=ROOT/'configs'/'paper_sources.json'


def prepare_sources():
    manifest=json.loads(MANIFEST.read_text());report=[]
    for repo in manifest['sources']:
        for item in repo['files']:
            path=CACHE/repo['name']/item['path']
            if not path.exists():
                url=f"https://raw.githubusercontent.com/{repo['repository']}/{repo['commit']}/{item['path']}"
                data=urllib.request.urlopen(url,timeout=30).read()
                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            data=path.read_bytes()
            digest=hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
            if digest!=item['git_blob_sha'] or len(data)!=item['bytes']:
                raise RuntimeError(f'upstream source differs from pin: {path}')
            report.append(dict(repository=repo['repository'],commit=repo['commit'],path=item['path'],
                               git_blob_sha=digest,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)))
    return report


def source_tree(name,path):
    # Caller has run prepare_sources(); never silently substitute local code.
    return ast.parse((CACHE/name/path).read_text())


def definition(name,path,symbol,transform=None):
    tree=source_tree(name,path)
    found=[x for x in tree.body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name==symbol]
    if len(found)!=1:raise RuntimeError(f'upstream symbol mismatch: {symbol}')
    node=copy.deepcopy(found[0])
    if transform:node=transform(node)
    module=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    env={'np':np,'torch':torch,'nn':nn,'F':F,'grad':torch.autograd.grad}
    exec(compile(module,str(CACHE/name/path),'exec'),env)
    return env[symbol]


def gce_class():
    return definition('LfF','module/loss.py','GeneralizedCELoss')


def ema_class():
    return definition('LfF','util.py','EMA')


def upstream_mlp(seed):
    class FloatInputs(ast.NodeTransformer):
        def visit_BinOp(self,node):
            self.generic_visit(node)
            if isinstance(node.op,ast.Div) and isinstance(node.right,ast.Constant) and node.right.value==255:
                return node.left
            return node
    cls=definition('LfF','module/mlp.py','MLP',lambda n:FloatInputs().visit(n))
    torch.manual_seed(seed)
    model=cls(num_classes=2).double()
    # Source MLP is an image network. Replace its feature/classifier modules;
    # retain the original forward() and return_feat interface on float v_n.
    model.feature=nn.Sequential(nn.Linear(15,16,dtype=torch.float64),nn.Tanh())
    model.classifier=nn.Linear(16,2,dtype=torch.float64)
    return model


def source_loss_weights():
    """Execute original EMA/class-normalization/ratio statements from train.py."""
    tree=source_tree('LfF','train.py')
    train=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='train')
    loop=next(n for n in train.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='step')
    def is_update(node):
        return isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Attribute) and isinstance(node.value.func.value,ast.Name) and node.value.func.value.id=='sample_loss_ema_b' and node.value.func.attr=='update'
    start=next(i for i,n in enumerate(loop.body) if is_update(n))
    end=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='loss_weight' for t in n.targets))
    args=['sample_loss_ema_b','sample_loss_ema_d','loss_b','loss_d','index','label','num_classes']
    node=ast.FunctionDef(name='source_weights',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=a) for a in args],kwonlyargs=[],kw_defaults=[],defaults=[]),
        body=copy.deepcopy(loop.body[start:end+1])+[ast.Return(value=ast.Name(id='loss_weight',ctx=ast.Load()))],decorator_list=[])
    env={'np':np,'torch':torch}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'LfF/train.py::EMA_and_weights','exec'),env)
    return env['source_weights']


def static_source_ratio(bias_loss,main_loss):
    """Original ratio assignment, on frozen values (no dynamic EMA claim)."""
    tree=source_tree('LfF','train.py')
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='loss_weight' for t in n.targets))
    env={'loss_b':bias_loss,'loss_d':main_loss}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(node)],type_ignores=[])),'LfF/train.py::static_ratio','exec'),env)
    return env['loss_weight']


def paired_mixup(child,parent):
    """Original CAPMix mixup_data, with only lambda/index source AST changed."""
    size=len(child)
    class PairedSampling(ast.NodeTransformer):
        def visit_Call(self,node):
            self.generic_visit(node)
            if isinstance(node.func,ast.Attribute) and node.func.attr=='beta':return ast.Constant(.5)
            if isinstance(node.func,ast.Attribute) and node.func.attr=='randperm':
                # Source's .to(device) remains; global lambda/index are fixed.
                return ast.parse(f'torch.cat((torch.arange({size},{2*size}),torch.arange(0,{size})))',mode='eval').body
            return node
    fn=definition('CAPMix','models/CAPMix/network/model_hidden_mix.py','mixup_data',lambda n:PairedSampling().visit(n))
    x=torch.from_numpy(np.concatenate([child,parent])).double()
    y=torch.cat([torch.ones(size),torch.zeros(size)]).double()
    mixed,ya,yb,lam=fn(x,y,1.,'cpu')
    return mixed[:size].numpy(),(lam*ya[:size]+(1-lam)*yb[:size]).numpy()


def upstream_hvp():
    return definition('IMPACT','model/impact.py','hvp')


def source_hessian(theta,A,y,w,ridge):
    t=torch.tensor(theta,dtype=torch.float64,requires_grad=True)
    aa=torch.from_numpy(A);yy=torch.from_numpy(y);ww=torch.from_numpy(w)
    loss=torch.sum(ww*(F.softplus(aa@t)-yy*(aa@t)))+.5*ridge*torch.sum(t*t)
    fn=upstream_hvp();cols=[]
    for i in range(len(theta)):
        v=torch.zeros_like(t);v[i]=1
        cols.append(fn(loss,[t],[v])[0].detach().numpy())
    return np.column_stack(cols)
