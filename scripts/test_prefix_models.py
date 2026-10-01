"""Meaningful derivative/causal-label tests for handwritten research training."""
import unittest
import numpy as np
from scipy.special import expit
from kamp.prefix_models import PrefixMLP,bce_logits,train_prefix,predict

class PrefixTrainingChecks(unittest.TestCase):
    def test_bce_and_gce_gradients(self):
        rng=np.random.default_rng(9)
        X=rng.normal(size=(7,3)); y=np.array([0,1,0,1,1,0,1])
        model=PrefixMLP(3,4,seed=2,decay=0)
        for kind in ['BCE','GCE']:
            z=model.logits(X); py=np.where(y==1,expit(z),expit(-z))
            dz=(expit(z)-y)/len(y)
            if kind=='GCE': dz*=py**.7
            grads=model.gradients(X,dz)
            def loss():
                zz=model.logits(X)
                pp=np.where(y==1,expit(zz),expit(-zz))
                return bce_logits(zz,y).mean() if kind=='BCE' else ((1-pp**.7)/.7).mean()
            for p,g in zip(model.params,grads):
                for idx in np.ndindex(p.shape):
                    old=p[idx]; p[idx]=old+1e-6; a=loss(); p[idx]=old-1e-6; b=loss(); p[idx]=old
                    self.assertAlmostEqual(float(g[idx]),(a-b)/2e-6,places=6)
    def test_mask_not_an_inference_input(self):
        rng=np.random.default_rng(3); X=rng.normal(size=(18,15)); pos=X.copy()
        fit=train_prefix(X,pos,np.zeros(18,dtype=bool),0,'SYN-VCE',epochs=2)
        self.assertTrue(np.isfinite(predict(fit,X)).all())
        self.assertEqual(fit['history'][-1]['positive_weight_mass'],0)
        np.testing.assert_array_equal(predict(fit,X),predict(fit,pos))
    def test_seed_reproduction(self):
        rng=np.random.default_rng(5); X=rng.normal(size=(16,15)); pos=X+1
        a=train_prefix(X,pos,np.ones(16,bool),1,'SYN-LFF',epochs=2)
        b=train_prefix(X,pos,np.ones(16,bool),1,'SYN-LFF',epochs=2)
        np.testing.assert_array_equal(predict(a,pos),predict(b,pos))

if __name__=='__main__': unittest.main()
