#!/usr/bin/env python3
"""Reviewer-owned, read-only EXP015 checks; never scores locked/retrospective data.

Uses the mandatory shared raw canonicalization/burst loader. Features, serialized
network logits, stable loss, parent aggregation, acceptance, and threshold search
are computed here rather than delegated to producer result helpers. No output
artifact is written. Run with --root <repo> --scope primary|forward|reverse|all.

Independent audit-only correction (2026-10-02): preserve the original reviewer
script and zero-pad raw normal case IDs to the published N000 format. Only
features() case_id formatting changes; producer, model, config and frozen
scientific files remain untouched.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

MODES = ('SYN-OCE', 'SYN-OVCE', 'SYN-OLFF', 'SYN-HOFF', 'SYN-HCAP',
         'SYN-HFAIL', 'SYN-HINF', 'SYN-HSEQ', 'SYN-HSHUFF', 'SYN-HMORE')
RIVALS = ('SYN-HCAP', 'SYN-HFAIL', 'SYN-HINF', 'SYN-HSHUFF',
          'SYN-HMORE', 'SYN-OVCE')
NS = (2, 3, 4)
SCOPES = {'primary': {'fit': (0, 219), 'reference': (220, 285),
                      'threshold': (352, 411), 'evaluation': (286, 351)},
          'forward': {'fit': (0, 109), 'reference': (110, 131),
                      'threshold': (132, 175), 'evaluation': (176, 351)},
          'reverse': {'fit': (242, 351), 'reference': (220, 241),
                      'threshold': (176, 219), 'evaluation': (0, 175)}}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sigmoid(z):
    result = np.empty_like(z)
    positive = z >= 0
    result[positive] = 1 / (1 + np.exp(-z[positive]))
    ez = np.exp(z[~positive])
    result[~positive] = ez / (1 + ez)
    return result


def logits(item, X):
    w0, b0, w1, b1 = [np.asarray(x, dtype=float) for x in item['weights']]
    h = np.tanh(((X - item['mu']) / item['sd']) @ w0 + b0)
    return h @ w1 + b1


def features(samples, ids, n, signals):
    rows = []
    for burst, group in samples[samples.burst.isin(ids)].groupby('burst', sort=True):
        x = group[signals].iloc[:n].to_numpy(dtype=float)
        row = {'case_id': f'N{burst:03d}', 'evaluable': len(x) == n}
        row['X'] = np.concatenate([[v.mean(), v.std(ddof=1), v.min(), v.max(),
                                   np.abs(np.diff(v)).mean()] for v in x.T]) if len(x) == n else None
        rows.append(row)
    return rows


def threshold_search(S, cap):
    """Empirical shared-q followed by strict upper-tail N-to-2 descent."""
    grids = [np.sort(x[np.isfinite(x)]) for x in S.T]
    qs = sorted({j / len(g) for g in grids for j in range(len(g) + 1)}, reverse=True)
    count = lambda th: int((np.isfinite(S) & (S > th)).any(axis=1).sum())
    best = None
    for q in qs:
        th = np.asarray([g[int(np.ceil(q * (len(g) - 1)))] for g in grids])
        alarms = count(th)
        if alarms > cap:
            break
        best = (q, th, alarms)
    assert best is not None
    q, original, shared_count = best
    th = original.copy()
    lowered = [0, 0, 0]
    for j in (2, 1, 0):
        for value in np.unique(grids[j])[::-1]:
            if value >= th[j]:
                continue
            trial = th.copy()
            trial[j] = value
            if count(trial) > cap:
                break
            th = trial
            lowered[j] += 1
    return {'shared_q': float(q), 'thresholds': th, 'shared_q_thresholds': original,
            'shared_q_val_alarms': shared_count, 'achieved': count(th),
            'ranks_lowered': dict(zip(NS, lowered))}


def expected_grid():
    cells = [(f, s, 1, o) for f in ('AI2_constant_shift', 'AI1_constant_shift')
             for s in (.25, .5, 1., 2.) for o in (1, 3)]
    cells += [('AI0_localized_sample3_shift', s, 1, 3) for s in (.25, .5, 1., 2.)]
    cells += [('all_channel_gain', .02, 0, 1), ('normal', 0., 0, 1)]
    return {(*c, n, b) for c in cells for n in NS for b in (1, 6)}


def result_checks(results):
    r = results.copy()
    r['mode'] = r.detector.str.replace(r'\.s[0-9]+$', '', regex=True)
    cols = ['family', 'severity', 'label', 'onset', 'prefix', 'budget']
    expected = expected_grid()
    for mode in MODES:
        for seed in (0, 1, 2):
            x = r[(r['mode'] == mode) & (r.seed == seed)]
            cells = list(x[cols].itertuples(index=False, name=None))
            assert len(cells) == len(set(cells)) and set(cells) == expected, (mode, seed)
            assert np.isfinite(x.parent_mean_alarm).all()
            assert x.parent_mean_alarm.between(0, 1).all()
            assert (x[['children', 'unique_parents']] > 0).all().all()
    for _, g in r[r['mode'].isin(MODES)].groupby(cols):
        assert len(g) == 30 and g.children.nunique() == 1 and g.unique_parents.nunique() == 1
    keys = ['mode', 'family', 'severity', 'label', 'onset', 'budget']
    m = r[r.prefix.eq(4)].groupby(keys).parent_mean_alarm.mean()
    checks = []
    for rival in RIVALS:
        for key, value in m.loc['SYN-HSEQ'].items():
            family, severity, label, onset, budget = key
            detect = ((family in {'AI2_constant_shift', 'AI1_constant_shift'} and onset == 1)
                      or family == 'AI0_localized_sample3_shift')
            if not (detect or family in {'normal', 'all_channel_gain'}):
                continue
            old = float(m.loc[(rival,) + key])
            delta = float(value - old)
            passed = delta >= -.02 - 1e-12 if detect else delta <= 1e-12
            checks.append({'rival': rival, 'family': family, 'severity': float(severity),
                           'budget': int(budget), 'onset': int(onset), 'detection': detect,
                           'hseq': float(value), 'rival_rate': old, 'delta': delta,
                           'passed': bool(passed)})
    normal = [c for c in checks if c['family'] == 'normal']
    return {'required_cells_per_detector_seed': len(expected),
            'constraints_pass': all(c['passed'] for c in checks),
            'strict_normal_benefit': all(c['delta'] < -1e-12 for c in normal),
            'check_count': len(checks), 'failures': [c for c in checks if not c['passed']],
            'detection_checks_pass': all(c['passed'] for c in checks if c['detection']),
            'normal_comparisons': normal}


def prediction_checks(pred, results):
    identity = ['case_id', 'prefix', 'budget', 'policy']
    assert not pred.duplicated(['detector'] + identity).any()
    expected = None
    labels = None
    for detector, g in pred.groupby('detector'):
        indexed = g.set_index(identity).sort_index()
        meta = indexed[['parent_id', 'evidence', 'family', 'severity', 'role', 'label', 'onset']]
        if expected is None:
            expected, labels = indexed.index, meta
        else:
            assert indexed.index.equals(expected), detector
            assert meta.equals(labels), detector
    keys = ['detector', 'seed', 'evidence', 'family', 'severity', 'role', 'prefix', 'budget', 'label', 'onset']
    parent = pred.groupby(keys + ['parent_id']).alarm.mean()
    means = parent.groupby(level=keys).mean()
    saved = results.set_index(keys).parent_mean_alarm.sort_index()
    assert means.index.equals(saved.index)
    assert np.allclose(means.to_numpy(), saved.to_numpy(), rtol=1e-10, atol=1e-12)
    assert pred.role.eq('development').all()
    assert pred.alarm.isin([0, 1]).all() and pred.abstain.isin([0, 1]).all()
    return {'rows': len(pred), 'detectors': int(pred.detector.nunique()),
            'common_case_policy_rows_per_detector': len(expected),
            'unique_identity_and_exact_metadata': True,
            'parent_mean_results_recomputed': True}


def scope_checks(root, name, samples, signals):
    scope = SCOPES[name]
    out = root / 'results/g4/sequential_v3'
    if name != 'primary':
        out = out / 'controls' / name
    config_hash = sha(root / 'configs/prefix_sequential_v2.json')
    actual_scope = json.loads((out / 'scope.json').read_text())
    assert actual_scope['config_hash'] == config_hash
    assert all(list(scope[k]) == actual_scope[k] for k in scope)
    models = json.loads((out / 'models.json').read_text())
    assert set(models) == {f'{m}.s{s}' for m in MODES for s in (0, 1, 2)}
    result = pd.read_csv(out / 'results.csv')
    predpath = out / 'predictions.csv.gz'
    pred = pd.read_csv(predpath) if predpath.exists() else None
    predcheck = prediction_checks(pred, result) if pred is not None else {'status': 'full predictions not present in restored local subset'}
    tr = pd.read_csv(out / 'thresholds.csv')
    assert len(tr) == 62 and not tr.duplicated(['detector', 'seed', 'nominal_budget']).any()
    reference = pd.read_csv(out / 'head_convergence.csv')
    lossrows, normal_counts, probabilities, trace_errors, encoder_errors = [], {}, {}, [], []
    commonids = {}
    roles = {}
    for role, (lo, hi) in scope.items():
        ids = range(lo, hi + 1)
        roles[role] = {n: features(samples, ids, n, signals) for n in NS}
    for n in NS:
        commonids[n] = [x['case_id'] for x in roles['evaluation'][n] if x['evaluable']]
    for key, fs in sorted(models.items()):
        mode, seedstr = key.rsplit('.s', 1)
        seed = int(seedstr)
        eval_scores = np.full((len(roles['evaluation'][2]), 3), np.nan)
        th_scores = np.full((len(roles['threshold'][2]), 3), np.nan)
        for j, n in enumerate(NS):
            item = fs[str(n)]
            train = np.stack([x['X'] for x in roles['fit'][n] if x['evaluable']])
            assert np.allclose(item['mu'], train.mean(0), rtol=1e-10, atol=1e-12)
            assert np.allclose(item['sd'], np.maximum(train.std(0, ddof=1), 1e-8), rtol=1e-10, atol=1e-12)
            if mode.startswith('SYN-H'):
                assert item['bias_weights'] is None
                for wi in (0, 1):
                    assert np.array_equal(np.asarray(item['weights'][wi]), np.asarray(models[f'SYN-OVCE.s{seed}'][str(n)]['weights'][wi]))
            erows = roles['evaluation'][n]
            ok = np.array([x['evaluable'] for x in erows])
            X = np.stack([x['X'] for x in erows if x['evaluable']])
            z = logits(item, X)
            assert np.isfinite(z).all(), (key, n)
            p = sigmoid(z)
            eval_scores[ok, j] = p
            throws = roles['threshold'][n]
            okt = np.array([x['evaluable'] for x in throws])
            th_scores[okt, j] = sigmoid(logits(item, np.stack([x['X'] for x in throws if x['evaluable']])))
            if pred is not None:
                saved = pred[(pred.detector == key) & (pred.family == 'normal') & (pred.prefix == n) & (pred.budget == 1)].set_index('case_id')
                assert len(saved) == len(erows) and set(saved.index) == {x['case_id'] for x in erows}
                assert set(saved[saved.probability.notna()].index) == set(commonids[n])
                serial = saved.loc[commonids[n], 'probability'].to_numpy()
                err = float(np.max(np.abs(serial - p)))
                assert np.allclose(serial, p, rtol=1e-10, atol=1e-12), (key, n, err)
                probabilities[f'{key}:n{n}'] = err
            lossrows.append({'detector': key, 'prefix': n,
                             'normal_parents': len(erows), 'loss_parents': len(z),
                             'BCE': float(np.logaddexp(0, z).mean()), 'Brier': float((p * p).mean())})
            if mode.startswith('SYN-H'):
                refrows = roles['reference'][n]
                rz = logits(item, np.stack([x['X'] for x in refrows if x['evaluable']]))
                savedref = reference[(reference.detector == mode) & (reference.seed == seed) & (reference.prefix == n)]
                assert len(savedref) == 1
                assert np.isclose(np.logaddexp(0, rz).mean(), savedref.reference_bce.iloc[0], rtol=1e-10, atol=1e-12)
        for budget in (1, 6):
            cap = int(np.floor(len(roles['threshold'][2]) * budget / 120))
            calc = threshold_search(th_scores, cap)
            savedtr = tr[(tr.detector == mode) & (tr.seed == seed) & (tr.nominal_budget == budget)].iloc[0]
            assert savedtr.denominator == len(roles['threshold'][2]) and savedtr.achieved == calc['achieved']
            assert savedtr.descent_order == 'desc_N_to_2'
            assert np.isclose(savedtr.shared_q, calc['shared_q'], atol=1e-11, rtol=0)
            assert savedtr.shared_q_val_alarms == calc['shared_q_val_alarms']
            assert {int(k): v for k, v in json.loads(savedtr.ranks_lowered).items()} == calc['ranks_lowered']
            orig = json.loads(savedtr.shared_q_thresholds)
            assert np.allclose([orig[str(n)] for n in NS], calc['shared_q_thresholds'], rtol=1e-10, atol=1e-12)
            savedthresholds = np.asarray([savedtr[f'thr_n{n}'] for n in NS])
            assert np.allclose(savedthresholds, calc['thresholds'], rtol=1e-10, atol=1e-12)
            trace_errors.append(float(np.max(np.abs(savedthresholds - calc['thresholds']))))
            alarms = (np.isfinite(eval_scores) & (eval_scores > calc['thresholds'])).any(axis=1)
            normal_counts[f'{key}:budget{budget}'] = int(alarms.sum())
            reported = result[(result.detector == key) & (result.family == 'normal') & (result.prefix == 4) & (result.budget == budget)]
            assert len(reported) == 1 and reported.alarms.iloc[0] == alarms.sum()
    lossframe = pd.DataFrame(lossrows)
    loss_paths = [out / 'primary_normal_loss_checkpoint.csv', out / 'normal_loss.csv',
                  root / 'results/g4/sequential_v3/normal_loss_priority.csv']
    for path in loss_paths:
        if path.exists():
            savedloss = pd.read_csv(path)
            if 'scope' in savedloss:
                savedloss = savedloss[savedloss.scope.eq(name)]
            for row in savedloss.itertuples(index=False):
                key = row.detector if '.s' in row.detector else f'{row.detector}.s{row.seed}'
                calc = lossframe[(lossframe.detector == key) & (lossframe.prefix == row.prefix)]
                assert len(calc) == 1
                assert row.loss_parents == calc.loss_parents.iloc[0]
                assert np.isclose(row.normal_BCE, calc.BCE.iloc[0], rtol=1e-10, atol=1e-12)
                assert np.isclose(row.normal_Brier, calc.Brier.iloc[0], rtol=1e-10, atol=1e-12)
    idpath = out / 'normal_loss_common_ids.csv'
    if idpath.exists():
        savedids = pd.read_csv(idpath)
        for n in NS:
            ids = savedids[savedids.prefix == n].case_id.tolist()
            assert len(ids) == len(set(ids)) and set(ids) == set(commonids[n])
    checks = result_checks(result)
    guard = pd.read_csv(out / 'cell_guard.csv')
    assert np.isfinite(guard.predicted_risk_delta_after).all()
    assert (guard.predicted_risk_delta_after <= 1e-12).all()
    modes = lossframe.copy()
    modes['mode'] = modes.detector.str.replace(r'\.s[0-9]+$', '', regex=True)
    meanloss = modes.groupby(['mode', 'prefix'])[['BCE', 'Brier']].agg(['mean', 'std'])
    summaries = []
    for (mode, n), row in meanloss.iterrows():
        summaries.append({'mode': mode, 'prefix': int(n), 'BCE_mean': float(row[('BCE', 'mean')]),
                          'BCE_sd': float(row[('BCE', 'std')]), 'Brier_mean': float(row[('Brier', 'mean')]),
                          'Brier_sd': float(row[('Brier', 'std')])})
    return {'scope': name, 'hashes': {str(p.relative_to(root)): sha(p) for p in sorted(out.iterdir()) if p.is_file()},
            'config_hash': config_hash, 'predictions': predcheck,
            'shared_loss_denominators': {str(n): len(v) for n, v in commonids.items()},
            'logit_probability_max_abs_difference': max(probabilities.values(), default=None),
            'matched_scalers_and_frozen_head_encoders': True,
            'normal_alarms_from_saved_models': normal_counts,
            'threshold_trace_max_abs_difference': max(trace_errors),
            'loss': summaries, 'original_alarm_first': checks,
            'guard_cells': len(guard), 'guard_fallback_cells': int(guard.guard_fallback.sum())}


def recovery(root, primary):
    original = json.loads((root / 'research/checkpoints/2026-10-01_G4_primary_partial.json').read_text())
    recovered_result = pd.read_csv(root / 'results/g4/sequential_v3/results.csv')
    ref = pd.read_csv(root / 'results/g4/sequential_v3/head_convergence.csv')
    comparisons = []
    for record in original['normal_alarm_counts']:
        for budget in (1, 6):
            r = recovered_result[(recovered_result.family == 'normal') & (recovered_result.prefix == 4)
                                 & (recovered_result.budget == budget)
                                 & recovered_result.detector.str.startswith(record['mode'] + '.s')]
            counts = r.alarms.to_numpy()
            actual = {'mean': counts.mean(), 'min': counts.min(), 'max': counts.max(),
                      'sample_sd': counts.std(ddof=1) if len(counts) > 1 else None}
            for stat, old in record[f'budget{budget}'].items():
                if old is not None:
                    assert abs(float(actual[stat]) - old) <= 5e-7, (record['mode'], budget, stat)
                    comparisons.append(abs(float(actual[stat]) - old))
    for mode, stats in original['reference_bce_delta_at_n4'].items():
        values = ref[(ref.detector == mode) & (ref.prefix == 4)].delta_reference_bce.to_numpy()
        for stat, old in stats.items():
            actual = {'mean': values.mean(), 'min': values.min(), 'max': values.max()}[stat]
            assert abs(actual - old) <= 5e-7, (mode, stat)
            comparisons.append(abs(float(actual) - old))
    current = primary['original_alarm_first']
    assert current['constraints_pass'] == original['primary_registered_acceptance']['constraints_pass']
    assert current['strict_normal_benefit'] == original['primary_registered_acceptance']['strict_normal_benefit']
    assert primary['guard_cells'] == original['guard']['total_cells']
    assert primary['guard_fallback_cells'] == original['guard']['fallback_cells']
    return {'rounded_summary_comparisons': len(comparisons), 'maximum_absolute_difference': max(comparisons),
            'tolerance': 5e-7, 'agreement': True,
            'limit': 'Agreement with preserved observations only; lost original model/prediction bytes cannot be checked.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--scope', choices=['primary', 'forward', 'reverse', 'all'], default='primary')
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root / 'src'))
    from kamp.features import load_canonical_bursts
    from kamp.data_audit import SIGNALS
    samples = load_canonical_bursts('normal')
    requested = list(SCOPES) if args.scope == 'all' else [args.scope]
    scopes = [scope_checks(root, name, samples, SIGNALS) for name in requested]
    result = {'reviewer_script_sha256': sha(Path(__file__)), 'checks': scopes}
    if 'primary' in requested:
        result['recovery'] = recovery(root, scopes[requested.index('primary')])
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
