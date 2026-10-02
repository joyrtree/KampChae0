#!/usr/bin/env python3
"""Independent EXP015 artifact audit; no fitting or locked/real-report scores.

Only the common canonicalizer is imported. MLP, threshold, grouping, influence,
weight and loss calculations below are independent of producer evaluation code.
Writes only research/reviews/EXP015_recovered_*.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit
from kamp.data_audit import canonicalize

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / 'research/reviews'
BASE = ROOT / 'results/g4/sequential_v3'
CHANNELS = ['AI0_Vibration', 'AI1_Vibration', 'AI2_Current']
MODES = ['SYN-OCE', 'SYN-OVCE', 'SYN-OLFF', 'SYN-HOFF', 'SYN-HCAP',
         'SYN-HFAIL', 'SYN-HINF', 'SYN-HSEQ', 'SYN-HSHUFF', 'SYN-HMORE']
HEADS = MODES[3:]
RIVALS = ['SYN-HCAP', 'SYN-HFAIL', 'SYN-HINF', 'SYN-HSHUFF', 'SYN-HMORE', 'SYN-OVCE']
CELL = ['family', 'severity', 'sign', 'onset', 'mixup_depth']
NS = [2, 3, 4]
ACCESSED = set()


def read(path):
    path = ROOT / path
    ACCESSED.add(str(path.relative_to(ROOT)))
    return path


def close(a, b, rtol=1e-10, atol=1e-12):
    assert np.allclose(a, b, rtol=rtol, atol=atol, equal_nan=True), (np.shape(a), np.shape(b))


def raw_prefixes():
    # Stop before the first raw row after burst411; no locked payload decoded.
    manifest = pd.read_csv(read('data/processed/split_manifest_v1.csv'))
    cutoff = manifest.loc[manifest.burst_id.eq('N411'), 'end_ts'].iloc[0]
    rows = []
    with read('data/raw/press_data_normal.csv').open() as handle:
        for row in csv.DictReader(handle):
            if row['TimeStamp'] > cutoff:
                break
            rows.append(row)
    raw = pd.DataFrame(rows)
    for ch in CHANNELS:
        raw[ch] = pd.to_numeric(raw[ch])
    raw = canonicalize(raw).drop_duplicates(['TimeStamp'] + CHANNELS)
    dt = pd.to_datetime(raw.TimeStamp).diff().dt.total_seconds().fillna(0)
    raw['burst'] = (dt > .2).cumsum()
    parents = {int(i): g[CHANNELS].to_numpy(float) for i, g in raw.groupby('burst')}
    assert set(parents) == set(range(412))
    man = manifest[manifest.recording.eq('normal') & manifest.burst.le(411)].set_index('burst')
    assert all(len(x) == int(man.loc[b, 'n_samples']) for b, x in parents.items())
    return parents


def features(values, n):
    x = np.asarray(values)[:, :n]
    return np.concatenate([np.column_stack([x[:, :, c].mean(1), x[:, :, c].std(1, ddof=1),
            x[:, :, c].min(1), x[:, :, c].max(1), np.abs(np.diff(x[:, :, c], axis=1)).mean(1)])
            for c in range(3)], axis=1)


def raw_features(parents, bounds, n):
    ids = [i for i in range(bounds[0], bounds[1] + 1) if len(parents[i]) >= n]
    return ids, features(np.stack([parents[i][:n] for i in ids]), n)


def model_logits(item, X, teacher=False):
    W, b, v, a = [np.asarray(q, float) for q in item['bias_weights' if teacher else 'weights']]
    Z = (X - np.asarray(item['mu'])) / np.asarray(item['sd'])
    h = np.tanh(Z @ W + b)
    return h @ v + a, h


def generated(parents, fit, source, primary=False, train=False):
    eligible_fit = [i for i in range(fit[0], fit[1] + 1) if len(parents[i]) >= 4]
    scale = np.stack([parents[i][:4].mean(0) for i in eligible_fit]).std(0, ddof=1)
    if primary:
        role = 'train' if train else 'dev'
        meta = pd.read_csv(read(f'data/generated/prefix_v1/{role}_metadata.csv'))
        with np.load(read(f'data/generated/prefix_v1/{role}_prefixes.npz'), allow_pickle=False) as data:
            vals = data['signals'].copy()
        keep = meta.parent_burst.between(*source).to_numpy()
        meta, vals = meta.loc[keep].reset_index(drop=True), vals[keep]
    else:
        fit_hash = hashlib.sha256((json.dumps(eligible_fit, sort_keys=True, indent=2) + '\n').encode()).hexdigest()[:12]
        rows, values = [], []
        families = [('SC-P01', 'AI2_constant_shift', 2, [1, 3]),
                    ('SC-P02', 'AI1_constant_shift', 1, [1, 3])]
        if not train:
            families += [('SC-P03', 'all_channel_gain', None, [1]),
                         ('SC-P04', 'AI0_localized_sample3_shift', 0, [3])]
        for card, family, ch, onsets in families:
            for severity in ([.02] if card == 'SC-P03' else [.25, .5, 1., 2.]):
                for b in range(source[0], source[1] + 1):
                    if len(parents[b]) < 4:
                        continue
                    for sign in ([0] if card == 'SC-P03' else [-1, 1]):
                        for onset in onsets:
                            x = parents[b][:4].copy()
                            if card == 'SC-P03':
                                x *= 1.02
                            elif card == 'SC-P04':
                                x[2, ch] += sign * severity * scale[ch]
                            else:
                                x[onset - 1:, ch] += sign * severity * scale[ch]
                            x = canonicalize(pd.DataFrame(x, columns=CHANNELS))[CHANNELS].to_numpy()
                            tag = f'{severity:g}'.replace('.', 'p')
                            rows.append(dict(case_id=f'prefix_v1.control-{fit_hash}.{card}.N{b:03d}.s{tag}.sign{sign}.o{onset}',
                                parent_id=f'N{b:03d}', parent_burst=b, family=family, severity=severity,
                                sign=sign, onset=onset, card_id=card, generated_label=int(card != 'SC-P03')))
                            values.append(x)
        meta, vals = pd.DataFrame(rows), np.stack(values)
    assert meta.case_id.is_unique
    assert meta.parent_burst.between(*source).all()
    for i, row in enumerate(meta.itertuples()):
        expected = parents[row.parent_burst][:4].copy()
        if row.card_id == 'SC-P03':
            expected *= 1.02
        elif row.card_id == 'SC-P04':
            expected[2, 0] += row.sign * row.severity * scale[0]
        else:
            ch = 2 if row.card_id == 'SC-P01' else 1
            expected[row.onset - 1:, ch] += row.sign * row.severity * scale[ch]
        expected = canonicalize(pd.DataFrame(expected, columns=CHANNELS))[CHANNELS].to_numpy()
        assert np.array_equal(expected, vals[i]), row.case_id
    return meta, vals, scale, eligible_fit


def thresholds(S, cap):
    finite = np.isfinite(S)
    grids = [S[finite[:, i], i] for i in range(3)]
    qs = sorted({1.} | {k / len(s) for s in grids for k in range(len(s) + 1)}, reverse=True)
    count = lambda t: int(((S > np.array(t)) & finite).any(1).sum())
    best = None
    for q in qs:
        t = [float(np.quantile(s, q, method='higher')) for s in grids]
        if count(t) > cap:
            break
        best = (q, t, count(t))
    assert best is not None
    q, base, count0 = best
    t = base.copy()
    lower = [0, 0, 0]
    for i in [2, 1, 0]:
        for v in sorted(set(grids[i][grids[i] < t[i]]), reverse=True):
            trial = t.copy()
            trial[i] = v
            if count(trial) > cap:
                break
            t = trial
            lower[i] += 1
    assert count(t) <= cap
    return np.array(t), dict(shared_q=q, shared_q_val_alarms=count0,
                            shared_q_thresholds=base, ranks_lowered=lower, achieved=count(t))


def scores(models, mode, n, X, parents, fit):
    if mode != 'B-MATCHED.s0':
        z, _ = model_logits(models[mode][str(n)], X)
        assert np.isfinite(z).all()
        return expit(z), z
    _, tr = raw_features(parents, fit, n)
    mu, sd = tr.mean(0), tr.std(0, ddof=1)
    Z = (tr - mu) / sd
    center = Z.mean(0)
    precision = np.linalg.pinv(np.cov(Z, rowvar=False, ddof=1), rcond=1e-10, hermitian=True)
    Q = (X - mu) / sd - center
    return np.einsum('ij,jk,ik->i', Q, precision, Q), None


def group_results(pred):
    keys = ['detector', 'seed', 'evidence', 'family', 'severity', 'role', 'prefix', 'budget', 'label', 'onset']
    rows = []
    for key, g in pred.groupby(keys, dropna=False):
        finite = np.isfinite(g.probability)
        probability = g.loc[finite, 'probability']
        rows.append(dict(zip(keys, key), children=len(g), unique_parents=g.parent_id.nunique(),
             alarms=int(g.alarm.sum()), parent_mean_alarm=float(g.groupby('parent_id').alarm.mean().mean()),
             abstentions=int(g.abstain.sum()), probability_defined=int(finite.sum()),
             brier_common_scenario_label=float(((g.loc[finite, 'label'] - probability)**2).mean()) if finite.any() else np.nan,
             brier_visible_target=float(((g.loc[finite, 'label'] * g.loc[finite, 'prefix_visible'] - probability)**2).mean()) if finite.any() else np.nan))
    return pd.DataFrame(rows), keys


def paired_checks(pred, out):
    saved = pd.read_csv(read(out.relative_to(ROOT) / 'paired_errors.csv'))
    cell = ['evidence', 'family', 'severity', 'role', 'prefix', 'budget', 'policy', 'label']
    counts = 0
    for seed in [0, 1, 2]:
        for onset in [1, 3]:
            for rival in RIVALS:
                names = sorted([f'SYN-HSEQ.s{seed}', f'{rival}.s{seed}'])
                subset = pred[(pred.onset.eq(onset) | pred.family.eq('normal')) & pred.detector.isin(names)]
                a = subset[subset.detector.eq(names[0])].set_index(['case_id', 'prefix', 'budget'], drop=False).sort_index()
                b = subset[subset.detector.eq(names[1])].set_index(['case_id', 'prefix', 'budget'], drop=False).sort_index()
                assert a.index.equals(b.index)
                assert np.array_equal(a[cell].to_numpy(), b[cell].to_numpy())
                wa, wb = a.alarm.ne(a.label), b.alarm.ne(b.label)
                data = a[cell + ['parent_id']].reset_index(drop=True).copy()
                for column, mask in [('both_wrong', wa & wb), ('left_only_wrong', wa & ~wb),
                                      ('right_only_wrong', ~wa & wb), ('neither_wrong', ~wa & ~wb)]:
                    data[column] = mask.to_numpy(int)
                sg = saved[saved.left.eq(names[0]) & saved.right.eq(names[1]) &
                           saved.seed_group.eq(seed) & saved.onset.eq(onset)].set_index(cell)
                for key, g in data.groupby(cell):
                    row = sg.loc[key]
                    assert int(row.children) == len(g) and int(row.unique_parents) == g.parent_id.nunique()
                    for c in ['both_wrong', 'left_only_wrong', 'right_only_wrong', 'neither_wrong']:
                        assert int(row[c]) == int(g[c].sum())
                        close(row['parent_mean_' + c], g.groupby('parent_id')[c].mean().mean())
                    counts += 1
    return counts


def gate(rows, scope):
    rows = rows[rows.prefix.eq(4)].copy()
    rows['mode'] = rows.detector.str.replace(r'\.s\d+$', '', regex=True)
    keys = ['family', 'severity', 'budget', 'label', 'onset']
    rate = rows.groupby(['mode'] + keys).parent_mean_alarm.mean()
    checks = []
    for rival in RIVALS:
        for key, hseq in rate.loc['SYN-HSEQ'].items():
            family, severity, budget, label, onset = key
            detection = ((family in ['AI2_constant_shift', 'AI1_constant_shift'] and onset == 1)
                         or family == 'AI0_localized_sample3_shift')
            if not detection and family not in ['normal', 'all_channel_gain']:
                continue
            old = rate.loc[(rival,) + key]
            delta = hseq - old
            checks.append(dict(scope=scope, rival=rival, family=family, severity=severity, budget=budget,
                 onset=onset, hseq=hseq, rival_rate=old, delta=delta,
                 passed=bool(delta >= -.02 - 1e-12 if detection else delta <= 1e-12)))
    checks = pd.DataFrame(checks)
    normal = checks[checks.family.eq('normal')]
    return checks, dict(constraints_pass=bool(checks.passed.all()),
            strict_normal_benefit=bool((normal.delta < -1e-12).all()),
            detection_failures=int((~checks.passed & ~checks.family.isin(['normal', 'all_channel_gain'])).sum()),
            actual_normal_failures=int((~checks.passed & checks.family.eq('normal')).sum()),
            P03_failures=int((~checks.passed & checks.family.eq('all_channel_gain')).sum()))


def weights_audit(out, models, parents, contract, primary):
    meta, values, _, _ = generated(parents, contract['fit'], contract['fit'], primary=primary, train=True)
    keep = meta.card_id.isin(['SC-P01', 'SC-P02'])
    meta, values = meta[keep].reset_index(drop=True), values[keep]
    parent = np.stack([parents[b][:4] for b in meta.parent_burst])
    mixed = canonicalize(pd.DataFrame(((parent + values) / 2).reshape(-1, 3), columns=CHANNELS))[CHANNELS].to_numpy().reshape(values.shape)
    audit = pd.read_csv(read(out.relative_to(ROOT) / 'training_weights.csv.gz'))
    cells = pd.read_csv(read(out.relative_to(ROOT) / 'cell_guard.csv'))
    conv = pd.read_csv(read(out.relative_to(ROOT) / 'head_convergence.csv'))
    assert len(audit) == len(meta) * 27
    assert len(conv) == 63
    assert conv.gradient_norm.max() < 1e-8 and conv.min_hessian_eigenvalue.min() > 0
    guard_count = 0
    for seed in [0, 1, 2]:
        for n in NS:
            item = models[f'SYN-OVCE.s{seed}'][str(n)]
            ti = models[f'SYN-OLFF.s{seed}'][str(n)]
            _, X0 = raw_features(parents, contract['fit'], n)
            _, Xr = raw_features(parents, contract['reference'], n)
            _, h0 = model_logits(item, X0)
            _, hr = model_logits(item, Xr)
            _, hc = model_logits(item, features(values, n))
            _, hp = model_logits(item, features(parent, n))
            _, hm = model_logits(item, features(mixed, n))
            Ap = np.column_stack([np.concatenate([hc, hm, (hc + hp) / 2]), np.ones(len(meta) * 3)])
            A0 = np.column_stack([h0, np.ones(len(h0))]); Ar = np.column_stack([hr, np.ones(len(hr))])
            y = np.r_[np.ones(len(meta)), np.full(len(meta) * 2, .5)]
            visible = np.r_[np.any(values[:, :n] != parent[:, :n], (1, 2)),
                            np.any(mixed[:, :n] != parent[:, :n], (1, 2)),
                            np.any(values[:, :n] != parent[:, :n], (1, 2))]
            wp = visible / (6 * len(meta))
            w = np.r_[np.full(len(A0), .5 / len(A0)), wp]
            A = np.concatenate([A0, Ap]); yy = np.r_[np.zeros(len(A0)), y]
            theta = np.r_[models[f'SYN-HCAP.s{seed}'][str(n)]['weights'][2], models[f'SYN-HCAP.s{seed}'][str(n)]['weights'][3]]
            prob = expit(A @ theta)
            H = A.T @ ((w * prob * (1 - prob))[:, None] * A) + .001 * np.eye(17)
            refgrad = Ar.T @ expit(Ar @ theta) / len(Ar)
            influence = -((expit(Ap @ theta) - y)[:, None] * Ap) @ np.linalg.solve(H, refgrad)
            zc, thc = model_logits(ti, features(values, n), True)
            zp, thp = model_logits(ti, features(parent, n), True)
            zm, _ = model_logits(ti, features(mixed, n), True)
            teacher_v, teacher_a = np.asarray(ti['bias_weights'][2]), ti['bias_weights'][3]
            zl = ((thc + thp) / 2) @ teacher_v + teacher_a
            tz = np.r_[zc, zm, zl]
            tloss = np.logaddexp(0, tz) - y * tz
            mainloss = np.logaddexp(0, Ap @ theta) - y * (Ap @ theta)
            difficulty = tloss / (tloss + mainloss + 1e-8)
            g = audit[audit.detector_seed.eq(seed) & audit.prefix.eq(n)].reset_index(drop=True)
            mm = pd.concat([meta.assign(mixup_depth=d) for d in ['unmixed', 'input', 'latent']], ignore_index=True)
            assert g.case_id.tolist() == mm.case_id.tolist()
            assert np.array_equal(g.visible, visible)
            close(g.target, y); close(g.base_mass, wp)
            close(g.teacher_loss, tloss); close(g.relative_difficulty, difficulty)
            close(g.normal_risk_influence, influence)
            mm['visible'] = visible
            factors = {m: np.ones(len(mm)) for m in ['SYN-HFAIL', 'SYN-HINF', 'SYN-HSEQ', 'SYN-HSHUFF']}
            rng = np.random.default_rng(seed + 9000)
            for _, subgroup in mm[mm.visible].groupby(CELL, sort=True):
                ix = subgroup.index.to_numpy(); k = len(ix)
                rank = lambda a: (pd.Series(a).rank(method='average').to_numpy() - 1) / (k - 1) if k > 1 else np.array([.5])
                rd, ri = rank(difficulty[ix]), rank(influence[ix])
                local = {'SYN-HFAIL': .5 + rd, 'SYN-HINF': 1 - .5 * ri,
                         'SYN-HSEQ': (1 + .5 * rd * (influence[ix] <= 0)) * (1 - .5 * ri)}
                local = {m: f / f.mean() for m, f in local.items()}
                delta = float(wp[ix] @ ((local['SYN-HSEQ'] - 1) * influence[ix]))
                if delta > 1e-12:
                    guard_count += 1
                    local['SYN-HSEQ'] = np.ones(k)
                assert wp[ix] @ ((local['SYN-HSEQ'] - 1) * influence[ix]) <= 1e-12
                local['SYN-HSHUFF'] = rng.permutation(local['SYN-HSEQ'])
                for m, f in local.items():
                    close(wp[ix] @ f, wp[ix].sum(), rtol=1e-12, atol=1e-14)
                    factors[m][ix] = f
            for mode, factor in factors.items():
                close(g[mode + '_factor'], factor)
            for mode in HEADS:
                saved = models[f'{mode}.s{seed}'][str(n)]
                assert saved['bias_weights'] is None
                for k in ['mu', 'sd']:
                    assert saved[k] == item[k]
                assert saved['weights'][:2] == item['weights'][:2]
                th = np.r_[saved['weights'][2], saved['weights'][3]]
                aa, yt, wt = A, yy, w.copy()
                if mode == 'SYN-HOFF':
                    aa = np.concatenate([A0, Ap[:len(meta)]])
                    yt = np.r_[np.zeros(len(A0)), np.ones(len(meta))]
                    wt = np.r_[w[:len(A0)], wp[:len(meta)] * 3]
                elif mode == 'SYN-HMORE':
                    aa = np.concatenate([A0, Ar, Ap]); yt = np.r_[np.zeros(len(A0) + len(Ar)), y]
                    wt = np.r_[np.full(len(A0) + len(Ar), .5 / (len(A0) + len(Ar))), wp]
                elif mode in factors:
                    wt[len(A0):] *= factors[mode]
                grad = aa.T @ (wt * (expit(aa @ th) - yt)) + .001 * th
                assert np.linalg.norm(grad) < 1e-8
                cc = conv[conv.detector.eq(mode) & conv.seed.eq(seed) & conv.prefix.eq(n)].iloc[0]
                close(np.linalg.norm(grad), cc.gradient_norm, atol=1e-12)
                close(np.logaddexp(0, Ar @ th).mean(), cc.reference_bce)
    assert guard_count == int(cells.guard_fallback.sum())
    return dict(weight_rows=len(audit), guarded_cells=len(cells), fallback_cells=guard_count,
                head_states=63, max_saved_gradient=float(conv.gradient_norm.max()))


def audit_scope(name, out, parents):
    relative = out.relative_to(ROOT)
    contract = json.loads(read(relative / 'scope.json').read_text())
    models = json.loads(read(relative / 'models.json').read_text())
    assert set(models) == {f'{m}.s{s}' for m in MODES for s in [0, 1, 2]}
    assert all(set(fs) == {'2', '3', '4'} for fs in models.values())
    pred = pd.read_csv(read(relative / 'predictions.csv.gz'))
    thr = pd.read_csv(read(relative / 'thresholds.csv'))
    meta, values, scale, fit_ids = generated(parents, contract['fit'], contract['evaluation'], primary=name == 'primary')
    if name != 'primary':
        params = json.loads(read(relative / 'generator_parameters.json').read_text())
        close([params['injection_scales'][ch] for ch in CHANNELS], scale)
        assert params['parameter_fit_parent_ids'] == [f'N{i:03d}' for i in fit_ids]
        # This file records generate_for_parents(fit, fit), not evaluation generation.
        assert params['source_parent_ids'] == [f'N{i:03d}' for i in fit_ids]
    config = read('configs/prefix_sequential_v2.json')
    assert contract['config_hash'] == hashlib.sha256(config.read_bytes()).hexdigest()
    raw_ids = [f'N{i:03d}' for i in range(contract['evaluation'][0], contract['evaluation'][1] + 1)]
    case_ids = raw_ids + meta.case_id.tolist()
    model_ids = sorted(set(models) | {'B-MATCHED.s0'})
    assert set(pred.detector) == set(model_ids)
    assert len(pred) == len(case_ids) * 31 * 6
    assert not pred.duplicated(['detector', 'case_id', 'prefix', 'budget', 'policy']).any()
    assert pred.role.eq('development').all() and pred.policy.eq('sequential').all()
    assert pred.config_hash.eq(contract['config_hash']).all()
    assert pred.threshold_source.eq(f"normal_{contract['threshold'][0]}_{contract['threshold'][1]}").all()
    evidence_mismatch = pred[pred.family.eq('all_channel_gain')].evidence.ne('measurement corruption').any()
    assert pred[pred.family.eq('all_channel_gain')].label.eq(0).all()
    assert not pred.parent_id.str.startswith('A').any()
    normal_loss = []; caps = []; max_score_error = 0.
    for detector in model_ids:
        seed = int(detector.rsplit('.s', 1)[1]); mode = detector.rsplit('.s', 1)[0]
        S = []; R = []; logits = {}; Xs = {}
        for n in NS:
            if detector != 'B-MATCHED.s0':
                _, fitted_features = raw_features(parents, contract['fit'], n)
                close(models[detector][str(n)]['mu'], fitted_features.mean(0))
                close(models[detector][str(n)]['sd'], np.maximum(fitted_features.std(0, ddof=1), 1e-8))
            ids, X = raw_features(parents, contract['threshold'], n)
            score, _ = scores(models, detector, n, X, parents, contract['fit'])
            all_val = np.full(contract['threshold'][1] - contract['threshold'][0] + 1, np.nan)
            all_val[np.array(ids) - contract['threshold'][0]] = score
            S.append(all_val)
            ids, X = raw_features(parents, contract['evaluation'], n)
            score, z = scores(models, detector, n, X, parents, contract['fit'])
            all_eval = np.full(len(raw_ids), np.nan)
            all_eval[np.array(ids) - contract['evaluation'][0]] = score
            syn, _ = scores(models, detector, n, features(values, n), parents, contract['fit'])
            R.append(np.r_[all_eval, syn]); logits[n] = (ids, z)
        S, R = np.column_stack(S), np.column_stack(R)
        for budget in [1, 6]:
            cap = int(np.floor(len(S) * budget / 120))
            exact, trace = thresholds(S, cap)
            tt = thr[thr.detector.eq(mode) & thr.seed.eq(seed) & thr.nominal_budget.eq(budget)].iloc[0]
            close(tt[[f'thr_n{n}' for n in NS]].to_numpy(float), exact)
            assert int(tt.achieved) == trace['achieved'] <= cap
            assert int(tt.denominator) == len(S)
            close(tt.shared_q, trace['shared_q'])
            assert int(tt.shared_q_val_alarms) == trace['shared_q_val_alarms']
            close([json.loads(tt.shared_q_thresholds)[str(n)] for n in NS], trace['shared_q_thresholds'])
            assert [json.loads(tt.ranks_lowered)[str(n)] for n in NS] == trace['ranks_lowered']
            caps.append(dict(scope=name, detector=detector, budget=budget, cap=cap,
                             denominator=len(S), achieved=trace['achieved']))
            for i, n in enumerate(NS):
                g = pred[pred.detector.eq(detector) & pred.prefix.eq(n) & pred.budget.eq(budget)].set_index('case_id')
                assert set(g.index) == set(case_ids)
                g = g.loc[case_ids]
                assert g.seed.eq(seed).all()
                assert g.iloc[:len(raw_ids)].label.eq(0).all()
                synrows = g.iloc[len(raw_ids):]
                assert np.array_equal(synrows.label, meta.generated_label)
                for field in ['parent_id', 'family', 'severity', 'onset']:
                    assert np.array_equal(synrows[field], meta[field])
                parent_values = np.stack([parents[b][:4] for b in meta.parent_burst])
                visible = (meta.generated_label.to_numpy() == 1) & np.any(values[:, :n] != parent_values[:, :n], (1, 2))
                assert np.array_equal(synrows.prefix_visible, visible)
                close(g.score.to_numpy(), R[:, i])
                finite = np.isfinite(R[:, i])
                max_score_error = max(max_score_error, float(np.max(np.abs(g.score.to_numpy()[finite] - R[finite, i]))))
                hit = (R[:, :i + 1] > exact[:i + 1]) & np.isfinite(R[:, :i + 1])
                alarms = hit.any(1)
                first = np.where(alarms, np.argmax(hit, axis=1) + 2, np.nan)
                assert np.array_equal(g.alarm.to_numpy(bool), alarms), (name, detector, n, budget, 'alarms')
                close(g.first_alarm_prefix.to_numpy(), first)
                assert np.array_equal(g.abstain.to_numpy(bool), ~np.isfinite(R[:, :i + 1]).any(1))
                close(g.threshold.to_numpy(), np.full(len(g), exact[i]))
                if detector == 'B-MATCHED.s0':
                    assert g.probability.isna().all()
                else:
                    close(g.probability.to_numpy(), R[:, i])
                    assert g.probability_target.eq('detector_specific_training_objective').all()
                    ids, z = logits[n]
                    assert np.isfinite(z).all()
                    normal_loss.append(dict(scope=name, detector=detector, seed=seed, prefix=n, budget=budget,
                         normal_parents=len(raw_ids), loss_parents=len(ids), undefined_probability=len(raw_ids) - len(ids),
                         normal_BCE=float(np.logaddexp(0, z).mean()), normal_Brier=float((expit(z)**2).mean()),
                         alarms=int(alarms[:len(raw_ids)].sum()), abstentions=int((~np.isfinite(R[:len(raw_ids), :i + 1]).any(1)).sum())))
    recalculated, keys = group_results(pred)
    published = pd.read_csv(read(relative / 'results.csv')).set_index(keys).sort_index()
    computed = recalculated.set_index(keys).sort_index()
    assert computed.index.equals(published.index)
    for col in computed:
        close(computed[col], published[col])
    checks, verdict = gate(recalculated, name)
    paired_cells = paired_checks(pred, out)
    absent = pred[pred.label.eq(1) & ~pred.prefix_visible]
    absent_result, _ = group_results(absent)
    absent_result.to_csv(REVIEW / f'EXP015_recovered_{name}_absent_alarms.csv', index=False, float_format='%.17g')
    weight_checks = weights_audit(out, models, parents, contract, name == 'primary')
    ids = pd.read_csv(read(relative / 'normal_loss_common_ids.csv'))
    for n in NS:
        expected = {f'N{i:03d}' for i in raw_features(parents, contract['evaluation'], n)[0]}
        assert set(ids[ids.prefix.eq(n)].case_id) == expected
        assert len(ids[ids.prefix.eq(n)]) == len(expected)
    return dict(scope=name, prediction_rows=len(pred), generated_children=len(meta), all_normal_parents=len(raw_ids),
         generated_parents=meta.parent_id.nunique(), fit_eligible_parents=len(fit_ids), cap_rows=len(caps),
         independently_checked_HSEQ_paired_cells=paired_cells,
         max_serialized_score_error=max_score_error, evidence_class_mismatch=bool(evidence_mismatch),
         verdict=verdict, weights=weight_checks), pd.DataFrame(normal_loss), checks, pd.DataFrame(caps)


def storage_checks():
    result = []
    for manifest in sorted(BASE.rglob('*.parts/manifest.json')):
        read(manifest.relative_to(ROOT))
        m = json.loads(manifest.read_text()); chunks = []
        assert m['version'] == 1
        for p in m['parts']:
            assert Path(p['name']).name == p['name']
            b = read(manifest.parent.relative_to(ROOT) / p['name']).read_bytes()
            assert len(b) == p['bytes'] and hashlib.sha256(b).hexdigest() == p['sha256']
            chunks.append(b)
        b = b''.join(chunks)
        assert len(b) == m['bytes'] and hashlib.sha256(b).hexdigest() == m['sha256']
        original = manifest.parent.with_name(manifest.parent.name[:-6])
        assert original.name == m['filename']
        assert read(original.relative_to(ROOT)).read_bytes() == b, str(original)
        result.append(dict(file=str(original.relative_to(ROOT)), bytes=len(b), parts=len(chunks), sha256=m['sha256']))
    return result


def source_checks():
    manifest = json.loads(read('configs/paper_sources.json').read_text())
    preserved = json.loads(read('results/g4/sequential_v3/source_checks.json').read_text())
    checked = []
    for source in manifest['sources']:
        for item in source['files']:
            path = read(Path('.cache/paper_sources') / source['name'] / item['path'])
            b = path.read_bytes()
            git_blob = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
            assert git_blob == item['git_blob_sha'] and len(b) == item['bytes']
            recorded = next(r for r in preserved if r['repository'] == source['repository'] and r['path'] == item['path'])
            assert hashlib.sha256(b).hexdigest() == recorded['sha256']
            checked.append(dict(repository=source['repository'], commit=source['commit'], path=item['path'],
                                git_blob_sha=git_blob, sha256=recorded['sha256']))
    return checked


def main():
    for path in ['src/kamp/g4_g5_run.py', 'src/kamp/normal_loss_readout.py', 'src/kamp/prefix_study.py',
                 'src/kamp/prefix_sequential.py', 'src/kamp/source_training.py', 'src/kamp/paper_code.py',
                 'src/kamp/artifact_storage.py', 'src/kamp/g4_g5_report.py', 'src/kamp/g4_g5_reproduce.py',
                 'research/experiments/EXP-015/card.md', 'research/g4/OBJECTIVE_PRIORITY_2026-10-01.md']:
        read(path)
    parents = raw_prefixes()
    scopes, losses, checks, caps = [], [], [], []
    for name in ['primary', 'forward', 'reverse']:
        out = BASE if name == 'primary' else BASE / 'controls' / name
        s, l, c, t = audit_scope(name, out, parents)
        scopes.append(s); losses.append(l); checks.append(c); caps.append(t)
        print(json.dumps(s), flush=True)
    loss = pd.concat(losses, ignore_index=True)
    published = pd.read_csv(read('results/g4/sequential_v3/normal_loss_priority.csv'))
    keys = ['scope', 'detector', 'seed', 'prefix', 'budget']
    a, b = loss.set_index(keys).sort_index(), published.set_index(keys).sort_index()
    assert a.index.equals(b.index)
    for col in a:
        close(a[col], b[col])
    verdict = json.loads(read('results/g4/sequential_v3/development_verdict.json').read_text())
    for scope in scopes:
        for k in ['constraints_pass', 'strict_normal_benefit']:
            assert scope['verdict'][k] == verdict['scopes'][scope['scope']][k]
    assert verdict['verdict'] == 'REJECT'
    loss.to_csv(REVIEW / 'EXP015_recovered_independent_normal_loss.csv', index=False, float_format='%.17g')
    pd.concat(checks, ignore_index=True).to_csv(REVIEW / 'EXP015_recovered_independent_acceptance.csv', index=False, float_format='%.17g')
    pd.concat(caps, ignore_index=True).to_csv(REVIEW / 'EXP015_recovered_independent_caps.csv', index=False)
    result = dict(scopes=scopes, storage=storage_checks(), sources=source_checks(), independently_recomputed_loss_rows=len(loss),
                  original_verdict='REJECT', no_locked_or_retrospective_candidate_outcomes_accessed=True,
                  input_hashes={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sorted(ACCESSED)})
    (REVIEW / 'EXP015_recovered_artifact_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Independent artifact checks passed; see research/reviews/EXP015_recovered_artifact_audit.json')


if __name__ == '__main__':
    main()
