"""Derivative and mechanism contracts for the fixed sequential correction."""
import unittest
import numpy as np
import pandas as pd
from scipy.special import expit
from kamp.prefix_sequential import solve_head,normal_influence,factors_for_cells,canonical_mixture
from kamp.prefix_models import bce_logits

class SequentialChecks(unittest.TestCase):
    def test_influence_matches_retrained_finite_difference(self):
        rng=np.random.default_rng(31);A=np.column_stack([rng.normal(size=(80,5)),np.ones(80)])
        y=(rng.random(80)<.4).astype(float);w=np.full(80,1/80)
        ref=np.column_stack([rng.normal(size=(15,5)),np.ones(15)])
        t,H,d=solve_head(A,y,w)
        I=normal_influence(t,H,A,y,ref)
        for ix in (1,13,55):
            e=1e-5;wa=w.copy();wb=w.copy();wa[ix]+=e;wb[ix]-=e
            ta,_,_=solve_head(A,y,wa);tb,_,_=solve_head(A,y,wb)
            la=bce_logits(ref@ta,np.zeros(len(ref))).mean()
            lb=bce_logits(ref@tb,np.zeros(len(ref))).mean()
            self.assertAlmostEqual((la-lb)/(2*e),I[ix],places=5)
        self.assertLess(d['gradient_norm'],1e-8)

    def test_post_normalization_guard_mass_and_shuffle(self):
        m=pd.DataFrame({'family':['f']*8,'severity':[.25]*8,'sign':[1]*8,'onset':[1]*8,
                        'mixup_depth':['input']*8,'visible':[True]*8})
        d=np.array([.9,.1,.2,.3,.4,.5,.6,.7]);i=np.array([-1,-2,-3,-4,-5,-6,-7,-8.])
        b=np.full(8,.01)
        out,_,_,_,cells=factors_for_cells(m,d,i,0,b)
        for f in out.values():
            self.assertAlmostEqual((b*f).sum(),b.sum(),places=12)
            self.assertTrue((f>0).all())
        self.assertLessEqual(np.sum(b*(out['SYN-HSEQ']-1)*i),1e-12)
        np.testing.assert_array_equal(np.sort(out['SYN-HSEQ']),np.sort(out['SYN-HSHUFF']))

    def test_paired_mixture_no_preonset_change(self):
        x=np.ones((2,4,3));x[:,:,2]=119.20928955
        x=canonical_mixture(x,x)
        child=x.copy();child[:,2:,1]+=.001
        z=canonical_mixture(x,child)
        np.testing.assert_array_equal(x[:,:2],z[:,:2])
        self.assertTrue(np.any(x[:,2:]!=z[:,2:]))

if __name__=='__main__':unittest.main()
