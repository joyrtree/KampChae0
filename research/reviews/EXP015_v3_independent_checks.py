"""Independent critic fixtures: artificial arrays only, no KAMP signal reads.

Run: PYTHONPATH=src python research/reviews/EXP015_v3_independent_checks.py
No source-network training or candidate evaluation is performed.
"""
from unittest.mock import patch

import numpy as np
import pandas as pd

from kamp import paper_code as pc
from kamp import prefix_sequential as sq
from kamp.data_audit import canonicalize, SIGNALS
from kamp.g4_g5_run import acceptance
from kamp.prefix_models import PrefixMLP, bce_logits


def hessian_and_signed_influence():
    rng = np.random.default_rng(725)
    A = np.column_stack([rng.normal(size=(73, 16)), np.ones(73)])
    y = rng.choice([0., .5, 1.], size=73)
    w = rng.uniform(.5, 1.5, 73)
    w /= w.sum()
    reference = np.column_stack([rng.normal(size=(23, 16)), np.ones(23)])
    theta, analytic, _ = sq.solve_head(A, y, w)
    original = pc.upstream_hvp()
    assert original.__code__.co_filename.endswith('IMPACT/model/impact.py')
    calls = []

    def tracked(loss, params, vectors):
        calls.append(vectors[0].detach().numpy().copy())
        return original(loss, params, vectors)

    with patch.object(pc, 'upstream_hvp', return_value=tracked):
        actual = pc.source_hessian(theta, A, y, w, sq.RIDGE)
    np.testing.assert_array_equal(np.stack(calls), np.eye(17))
    np.testing.assert_allclose(actual, analytic, rtol=1e-12, atol=1e-14)
    influence = sq.normal_influence(theta, actual, A, y, reference)
    for ix in (0, 17, 72):
        eps = 1e-5
        up, down = w.copy(), w.copy()
        up[ix] += eps
        down[ix] -= eps
        tu, _, _ = sq.solve_head(A, y, up)
        td, _, _ = sq.solve_head(A, y, down)
        derivative = (bce_logits(reference @ tu, np.zeros(23)).mean()
                      - bce_logits(reference @ td, np.zeros(23)).mean()) / (2 * eps)
        np.testing.assert_allclose(derivative, influence[ix], rtol=2e-4, atol=1e-6)
    print('PASS official 17-basis HVP and signed infinitesimal reference-risk derivative')


def erased_input_mix_and_own_teacher_latent():
    parent = np.zeros((5, 4, 3))
    parent[:, :, 2] = 100 * (1e7 / 2**23)
    parent = canonicalize(pd.DataFrame(parent.reshape(-1, 3), columns=SIGNALS))[SIGNALS].to_numpy().reshape(parent.shape)
    child = parent.copy()
    child[0, 2:, 1] += .0001
    child[1, 2:, 1] += .001
    child[3:, 2:, 1] += .001
    cards = ['SC-P01_v1', 'SC-P02_v1', 'SC-P01_v1', 'SC-P03_v1', 'SC-P04_v1']
    meta = pd.DataFrame(dict(card_id=cards, case_id=[f'c{i}' for i in range(5)],
        parent_id=[f'p{i}' for i in range(5)], parent_burst=np.arange(5),
        family=['f1', 'f2', 'f1', 'stress', 'held'], severity=[.25, .5, .25, .02, .25],
        sign=1, onset=3))
    parents = {i: {'signals': parent[i]} for i in range(5)}
    fit = {'model': PrefixMLP(seed=7), 'bias': None, 'mu': np.zeros(15), 'sd': np.ones(15)}
    bias = {'model': PrefixMLP(seed=8), 'bias': PrefixMLP(seed=9), 'mu': np.zeros(15), 'sd': np.ones(15)}
    with patch.object(sq, '_normal_parents', return_value=(parents, [])):
        _, _, before, _, _ = sq.prepared_positives(fit, bias, meta, child, 2)
        A, targets, mass, out, teacher_loss = sq.prepared_positives(fit, bias, meta, child, 3)
    assert before.sum() == 0
    assert set(out.case_id) == {'c0', 'c1', 'c2'}
    np.testing.assert_array_equal(out.visible, [1, 1, 0, 0, 1, 0, 1, 1, 0])
    np.testing.assert_array_equal(mass, out.visible.astype(float) / 18)
    np.testing.assert_array_equal(targets, [1, 1, 1, .5, .5, .5, .5, .5, .5])
    np.testing.assert_array_equal(A[:, -1], np.ones(9))
    mixed = sq.canonical_mixture(parent[:3], child[:3])
    np.testing.assert_array_equal(mixed[:, :2], parent[:3, :2])
    np.testing.assert_array_equal(mixed[0], parent[0])
    assert np.any(mixed[1] != parent[1])
    teacher = bias['bias']
    zc, _ = teacher.forward(sq.array_features(child[:3], 3))
    zp, _ = teacher.forward(sq.array_features(parent[:3], 3))
    np.testing.assert_allclose(teacher_loss[-3:], bce_logits((zc + zp) * .5, np.full(3, .5)), rtol=1e-12, atol=1e-14)
    final = sq.with_head(fit, np.linspace(-.1, .1, 17))
    assert final['bias'] is None
    assert not np.shares_memory(final['model'].params[0], fit['model'].params[0])
    print('PASS erased canonical input mixture, absent prefix, held/stress exclusion, own-teacher latent, final teacher removal')


def gate_grid():
    modes = ('SYN-OCE', 'SYN-OVCE', 'SYN-OLFF') + sq.HEAD_MODES
    grid = [(f, s, 1, onset) for f in ('AI1_constant_shift', 'AI2_constant_shift')
            for s in (.25, .5, 1., 2.) for onset in (1, 3)]
    grid += [('AI0_localized_sample3_shift', s, 1, 3) for s in (.25, .5, 1., 2.)]
    grid += [('all_channel_gain', .02, 0, 1), ('normal', 0., 0, 1)]
    rows = []
    for mode in modes:
        for seed in (0, 1, 2):
            for family, severity, label, onset in grid:
                for prefix in (2, 3, 4):
                    for budget in (1, 6):
                        rate = .6 if label else .1
                        if family == 'normal' and mode != 'SYN-HSEQ': rate = .2
                        rows.append(dict(detector=f'{mode}.s{seed}', seed=seed, prefix=prefix,
                            budget=budget, family=family, severity=severity, label=label, onset=onset,
                            children=132 if label else 66, unique_parents=66, parent_mean_alarm=rate))
    complete = pd.DataFrame(rows)
    assert acceptance(complete)[1]['provisional_accept']
    weak = complete.family.eq('AI0_localized_sample3_shift') & complete.severity.eq(.25)
    hseq = complete.detector.str.startswith('SYN-HSEQ.')
    for broken in (complete[~weak], complete[~complete.detector.eq('SYN-OLFF.s2')],
                   complete[complete.family.eq('normal')]):
        try:
            acceptance(broken)
        except ValueError:
            pass
        else:
            raise AssertionError('incomplete evidence grid accepted')
    bad = complete.copy()
    bad.loc[weak & hseq & bad.prefix.eq(4), 'parent_mean_alarm'] = .57
    assert not acceptance(bad)[1]['constraints_pass']
    bad = complete.copy()
    bad.loc[0, 'children'] += 1
    try:
        acceptance(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('unequal exposure accepted')
    print('PASS complete-grid route; reject missing weak/seed/target evidence, unequal exposure, held-weak regression')


if __name__ == '__main__':
    pc.prepare_sources()
    hessian_and_signed_influence()
    erased_input_mix_and_own_teacher_latent()
    gate_grid()
