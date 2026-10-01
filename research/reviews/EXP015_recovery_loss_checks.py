"""Independent loss-readout audit using complete artificial cohorts only.

Run: PYTHONPATH=src python research/reviews/EXP015_recovery_loss_checks.py
No KAMP signals, learned KAMP states, or candidate outcomes are loaded.
"""
from pathlib import Path
import json
import tempfile
from unittest.mock import patch

import numpy as np
import pandas as pd

from kamp import normal_loss_readout as readout
from kamp.features import FEATURE_COLS


class ArtificialLogits:
    def __init__(self, nonfinite=False):
        self.nonfinite = nonfinite

    def forward(self, X):
        assert X.shape == (2, 15)
        return np.array([np.inf if self.nonfinite else 1000., -1000.]), np.zeros((2, 16))


def fixture():
    # All three parents remain in every alarm denominator. Only two have the
    # current causal prefix; the third is explicitly undefined, not discarded.
    frame = pd.DataFrame({name: [0., 0., 0.] for name in FEATURE_COLS})
    frame['burst'] = [286, 287, 288]
    frame['burst_id'] = ['p0', 'p1', 'p2']
    frame['evaluable'] = [True, True, False]
    frames = {n: frame.copy() for n in (2, 3, 4)}
    modes = ['SYN-OCE', 'SYN-OVCE', 'SYN-OLFF'] + list(readout.HEAD_MODES)
    assert len(modes) == 10
    models = {(mode, seed): {
        n: dict(model=ArtificialLogits(), mu=np.zeros(15), sd=np.ones(15))
        for n in (2, 3, 4)
    } for mode in modes for seed in (0, 1, 2)}
    rows = []
    for mode in modes + ['B-MATCHED']:
        for seed in ((0,) if mode == 'B-MATCHED' else (0, 1, 2)):
            for n in (2, 3, 4):
                for budget in (1, 6):
                    for ix in range(3):
                        rows.append(dict(detector=f'{mode}.s{seed}', seed=seed,
                            prefix=n, budget=budget, case_id=f'p{ix}', family='normal',
                            label=0, probability=(np.nan if ix == 2 or mode == 'B-MATCHED'
                                                  else float(ix == 0)),
                            alarm=int(ix == 0), abstain=int(ix == 2)))
    return frames, models, pd.DataFrame(rows)


def execute(frames, models, predictions):
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp)
        (out / 'scope.json').write_text(json.dumps(dict(fit=[0, 219], evaluation=[286, 351])))
        predictions.to_csv(out / 'predictions.csv.gz', index=False, compression='gzip')
        with patch.object(readout, 'raw_frames', return_value=(None, frames)), \
             patch.object(readout, 'load_models', return_value=models):
            result = readout.summarize(out, 'artificial-only')
        ids = pd.read_csv(out / 'normal_loss_common_ids.csv')
        return result, ids


def rejects(frames, models, predictions, expected):
    try:
        execute(frames, models, predictions)
    except ValueError as error:
        assert expected in str(error), str(error)
    else:
        raise AssertionError(f'invalid evidence accepted: {expected}')


def main():
    frames, models, p = fixture()
    result, ids = execute(frames, models, p)
    assert len(result) == 10 * 3 * 3 * 2 == 180
    assert not result.detector.str.startswith('B-MATCHED').any()
    np.testing.assert_array_equal(result.normal_BCE, np.full(180, 500.))
    np.testing.assert_array_equal(result.normal_Brier, np.full(180, .5))
    assert result.normal_parents.eq(3).all() and result.loss_parents.eq(2).all()
    assert result.undefined_probability.eq(1).all()
    assert result.alarms.eq(1).all() and result.abstentions.eq(1).all()
    assert set(ids.case_id) == {'p0', 'p1'} and len(ids) == 6
    assert set(ids.prefix) == {2, 3, 4}
    print('PASS complete 180-group grid; logits +/-1000 retain BCE500; Brier.5; all-parent alarms and shared two-parent loss IDs')

    chosen = p.detector.eq('SYN-OCE.s0') & p.prefix.eq(2) & p.budget.eq(1)
    broken = p.copy(); broken.loc[chosen, 'probability'] = np.nan
    rejects(frames, models, broken, 'all source probabilities undefined')
    rejects(frames, models, p[~chosen], 'model/seed/prefix/budget grid')
    incomplete = dict(models); incomplete.pop(('SYN-OVCE', 2))
    rejects(frames, incomplete, p, 'fixed source model states')
    print('PASS reject all-undefined source cohort, missing prediction group, missing fixed model state')

    missing_case = p[~(chosen & p.case_id.eq('p2'))]
    rejects(frames, models, missing_case, 'normal evaluation cohort changed')
    duplicate = pd.concat([p, p[chosen & p.case_id.eq('p0')]], ignore_index=True)
    rejects(frames, models, duplicate, 'shared causal-prefix IDs')
    wrong_label = p.copy(); wrong_label.loc[chosen & p.case_id.eq('p0'), 'label'] = 1
    rejects(frames, models, wrong_label, 'normal evaluation cohort changed')
    dropped_finite = p.copy(); dropped_finite.loc[chosen & p.case_id.eq('p0'), 'probability'] = np.nan
    rejects(frames, models, dropped_finite, 'shared causal-prefix IDs')
    wrong_probability = p.copy(); wrong_probability.loc[chosen & p.case_id.eq('p0'), 'probability'] = .999
    rejects(frames, models, wrong_probability, 'reproduce published normal probabilities')
    altered_models = {k: dict(v) for k, v in models.items()}
    altered_models[('SYN-OCE', 0)][2] = dict(models[('SYN-OCE', 0)][2], model=ArtificialLogits(nonfinite=True))
    rejects(frames, altered_models, p, 'nonfinite logit')
    print('PASS reject missing/duplicate/wrong-label cases, selective finite-case deletion, probability mismatch, nonfinite logit')


if __name__ == '__main__':
    main()
