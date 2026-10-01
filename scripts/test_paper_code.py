"""Check real upstream execution, not just a matching paper formula."""
import unittest
import numpy as np
import torch
from torch.nn import functional as F
from kamp.paper_code import prepare_sources,gce_class,ema_class,source_loss_weights,upstream_mlp,paired_mixup,source_hessian
from kamp.source_training import to_prefix
from kamp.prefix_sequential import solve_head

class SourceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):prepare_sources();torch.set_num_threads(1)

    def test_original_gce_gradient_includes_q(self):
        z=torch.tensor([[.2,-.3],[.7,.1]],dtype=torch.float64,requires_grad=True);y=torch.tensor([0,1])
        loss=gce_class()()(z,y).sum();loss.backward()
        p=z.detach().softmax(1);one=F.one_hot(y,2)
        expected=.7*p[torch.arange(2),y,None]**.7*(p-one)
        torch.testing.assert_close(z.grad,expected)

    def test_original_ema_class_weight_block(self):
        y=torch.tensor([0,0,1,1]);ix=torch.arange(4)
        eb=ema_class()(y,alpha=.7);ed=ema_class()(y,alpha=.7)
        lb=torch.tensor([1.,2.,3.,6.]);ld=torch.tensor([4.,2.,1.,2.])
        got=source_loss_weights()(eb,ed,lb,ld,ix,y,2)
        a=lb/torch.tensor([2.,2.,6.,6.]);b=ld/torch.tensor([4.,4.,2.,2.])
        torch.testing.assert_close(got,a/(a+b+1e-8))
        eb.update(torch.ones(4),ix)
        torch.testing.assert_close(eb.parameter,.7*lb+.3)

    def test_float64_training_to_original_float32_ema(self):
        m=upstream_mlp(3);X=torch.randn(8,15,dtype=torch.float64);y=torch.tensor([0]*4+[1]*4)
        eb=ema_class()(y,alpha=.7);ed=ema_class()(y,alpha=.7)
        loss=F.cross_entropy(m(X),y,reduction='none').detach()
        got=source_loss_weights()(eb,ed,loss.to(eb.parameter.dtype),loss.to(ed.parameter.dtype),torch.arange(8),y,2)
        self.assertEqual(eb.parameter.dtype,torch.float32)
        self.assertTrue(torch.isfinite(got).all())
        torch.testing.assert_close(got,torch.full((8,),.5))

    def test_source_network_conversion(self):
        m=upstream_mlp(4);x=torch.randn(19,15,dtype=torch.float64)
        with torch.no_grad():p=m(x).softmax(1)[:,1].numpy()
        fit=to_prefix(m,np.zeros(15),np.ones(15))
        np.testing.assert_allclose(p,fit['model'].probability(x.numpy()),rtol=1e-12,atol=1e-14)

    def test_source_mix_and_hvp(self):
        rng=np.random.default_rng(5);a=rng.normal(size=(20,4,3));b=rng.normal(size=a.shape)
        mix,y=paired_mixup(a,b)
        np.testing.assert_array_equal(mix,(a+b)*.5);np.testing.assert_array_equal(y,np.full(20,.5))
        X=np.column_stack([rng.normal(size=(30,4)),np.ones(30)])
        t,H,_=solve_head(X,rng.integers(0,2,30).astype(float),np.full(30,1/30))
        got=source_hessian(t,X,rng.integers(0,2,30).astype(float),np.full(30,1/30),.001)
        # BCE Hessian does not depend on the binary target.
        np.testing.assert_allclose(got,H,rtol=1e-12,atol=1e-14)

if __name__=='__main__':unittest.main()
