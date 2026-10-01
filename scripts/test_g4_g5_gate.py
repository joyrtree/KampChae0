"""A scientific acceptance gate must reject incomplete scenario coverage."""
import unittest
import pandas as pd
from kamp.g4_g5_run import acceptance,HEAD_MODES,NS

def fixture():
    rows=[]
    grid=[(f,s,1,o) for f in ('AI1_constant_shift','AI2_constant_shift')
          for s in (.25,.5,1.,2.) for o in (1,3)]
    grid += [('AI0_localized_sample3_shift',s,1,3) for s in (.25,.5,1.,2.)]
    grid += [('all_channel_gain',.02,0,1),('normal',0.,0,1)]
    for mode in ['SYN-OCE','SYN-OVCE','SYN-OLFF']+list(HEAD_MODES):
        for seed in (0,1,2):
            for family,severity,label,onset in grid:
                for n in NS:
                    for budget in (1,6):
                        rows.append(dict(detector=f'{mode}.s{seed}',seed=seed,family=family,
                            severity=severity,label=label,onset=onset,prefix=n,budget=budget,
                            children=10,unique_parents=5,parent_mean_alarm=.2 if label else .1))
    return pd.DataFrame(rows)

class CoverageChecks(unittest.TestCase):
    def test_missing_controls_targets_seeds_and_exposure_fail(self):
        full=fixture();_,v=acceptance(full)
        self.assertTrue(v['constraints_pass']);self.assertFalse(v['strict_normal_benefit'])
        for bad in (full[full.family.eq('normal')],full[full.severity.ne(.25)],
                    full[full.seed.ne(2)],full[full.family.ne('all_channel_gain')]):
            with self.assertRaises(ValueError):acceptance(bad)
        bad=full.copy();bad.loc[0,'children']=11
        with self.assertRaises(ValueError):acceptance(bad)

if __name__=='__main__':unittest.main()
