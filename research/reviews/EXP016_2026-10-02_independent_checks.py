#!/usr/bin/env python3
"""Reviewer-owned EXP016 audit. No producer imports, fitting, selection or writes.

Common mandatory canonicalizer; independent features, serialized MLP inference, matched B,
N-to-2 calibration, paired decisions, losses and retrospective metrics.
Writes only its reviewer JSON. Does not execute the lead-owned notebook rerun.
"""
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit
from kamp.data_audit import canonicalize

ROOT = Path(__file__).resolve().parents[2]
FINAL = 'results/g5/final_v3'
OUT = ROOT/'research/reviews/EXP016_2026-10-02_independent_checks.json'
CHANNELS = ['AI0_Vibration', 'AI1_Vibration', 'AI2_Current']
NS = (2, 3, 4)
MODES = ['SYN-OCE', 'SYN-OVCE', 'SYN-OLFF', 'SYN-HOFF', 'SYN-HCAP',
         'SYN-HFAIL', 'SYN-HINF', 'SYN-HSEQ', 'SYN-HSHUFF', 'SYN-HMORE']
DETECTORS = {f'{m}.s{s}' for m in MODES for s in range(3)} | {'B-MATCHED.s0'}
ACCESSED = set()
CHECKS = {}
MAX_ERROR = {}


def read(path):
    ACCESSED.add(path)
    return ROOT/path


def digest(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def close(name, actual, expected, rtol=1e-10, atol=1e-12):
    a, b = np.asarray(actual, float), np.asarray(expected, float)
    assert a.shape == b.shape, (name, a.shape, b.shape)
    assert np.allclose(a, b, rtol=rtol, atol=atol, equal_nan=True), name
    mask = np.isfinite(a) & np.isfinite(b)
    err = float(np.max(np.abs(a[mask]-b[mask]))) if mask.any() else 0.
    MAX_ERROR[name] = max(MAX_ERROR.get(name, 0.), err)


def raw_parents():
    man = pd.read_csv(read('data/processed/split_manifest_v1.csv'))
    output = {}
    for rec, fname, count in [('normal', 'press_data_normal.csv', 599),
                              ('abnormal', 'outlier_data.csv', 21)]:
        df = pd.read_csv(read('data/raw/'+fname))
        canonical = canonicalize(df)
        for ch in CHANNELS[:2]:
            df[ch] = np.round(df[ch].to_numpy(float), 4)
        quantum=1e7/2**23
        df[CHANNELS[2]] = np.round(df[CHANNELS[2]].to_numpy(float)/quantum)*quantum
        assert np.array_equal(canonical[CHANNELS].to_numpy(),df[CHANNELS].to_numpy())
        df = canonical
        df = df.drop_duplicates(['TimeStamp']+CHANNELS).reset_index(drop=True)
        time = pd.to_datetime(df.TimeStamp)
        df['burst'] = (time.diff().dt.total_seconds().fillna(0) > .2).cumsum()
        parents = {int(b): g[CHANNELS].to_numpy(float) for b, g in df.groupby('burst')}
        assert set(parents) == set(range(count))
        mm = man[man.recording.eq(rec)].set_index('burst')
        assert all(len(x) == mm.loc[b, 'n_samples'] for b, x in parents.items())
        output[rec] = parents
    return man, output


def features(values, n):
    x = np.asarray(values, float)[:, :n]
    return np.concatenate([np.column_stack([x[:,:,c].mean(1), x[:,:,c].std(1, ddof=1),
           x[:,:,c].min(1), x[:,:,c].max(1), np.abs(np.diff(x[:,:,c], axis=1)).mean(1)])
           for c in range(3)], axis=1)


def raw_features(parents, n):
    ids = [b for b, x in parents.items() if len(x) >= n]
    X = np.full((len(parents), 15), np.nan)
    X[ids] = features(np.stack([parents[b][:n] for b in ids]), n)
    return X


def infer(item, X):
    W, b, v, a = [np.asarray(x, float) for x in item['weights']]
    scaled = (X-np.asarray(item['mu']))/np.asarray(item['sd'])
    return np.tanh(scaled@W+b)@v+a


def calibration(scores, cap):
    finite = np.isfinite(scores)
    grid = {1.}
    for j in range(3):
        count = finite[:,j].sum()
        grid.update(k/count for k in range(count+1))
    def alarm(thr):
        return np.any(finite & (scores > thr), axis=1)
    best = None
    for q in sorted(grid, reverse=True):
        thr = np.array([np.quantile(scores[finite[:,j],j], q, method='higher') for j in range(3)])
        count = int(alarm(thr).sum())
        if count > cap:
            break
        best = (q, thr, count)
    assert best is not None
    q, initial, initial_count = best
    thr, ranks = initial.copy(), np.zeros(3, int)
    for j in (2, 1, 0):
        candidates = sorted(set(scores[finite[:,j],j]), reverse=True)
        for lower in candidates:
            if lower >= thr[j]:
                continue
            trial = thr.copy(); trial[j] = lower
            if alarm(trial).sum() > cap:
                break
            thr = trial; ranks[j] += 1
    count = int(alarm(thr).sum())
    assert count <= cap
    return dict(q=q, initial=initial, initial_count=initial_count,
                thresholds=thr, ranks=ranks, achieved=count)


def compare_table(name, published, calculated, keys, columns):
    assert not published.duplicated(keys).any(), name+' duplicate published rows'
    assert not calculated.duplicated(keys).any(), name+' duplicate calculated rows'
    a = published.set_index(keys).sort_index()
    b = calculated.set_index(keys).sort_index()
    assert a.index.equals(b.index), (name, 'coverage', len(a), len(b))
    for col in columns:
        close(name+'.'+col, a[col], b[col])
    CHECKS[name+'_rows'] = len(a)


def summaries(p):
    rows = []
    keys = ['detector','seed','evidence','family','severity','role','prefix','budget','label','onset']
    for key, g in p.groupby(keys, dropna=False, sort=True):
        per_parent = g.groupby('parent_id').alarm.mean()
        pp = g.probability.notna()
        rows.append(dict(zip(keys,key), children=len(g), unique_parents=len(per_parent),
            alarms=int(g.alarm.sum()), parent_mean_alarm=float(per_parent.mean()),
            abstentions=int(g.abstain.sum()), probability_defined=int(pp.sum()),
            brier_common_scenario_label=float(((g.loc[pp,'label']-g.loc[pp,'probability'])**2).mean()),
            brier_visible_target=float(((g.loc[pp,'label']*g.loc[pp,'prefix_visible']-g.loc[pp,'probability'])**2).mean())))
    return pd.DataFrame(rows), keys


def paired(p):
    rows = []
    cell = ['evidence','family','severity','role','prefix','budget','policy','label']
    identity = ['case_id','prefix','budget','policy']
    for seed in range(3):
        selected = p[p.seed.eq(seed) | p.detector.eq('B-MATCHED.s0')]
        for onset in (1,3):
            sub = selected[selected.onset.eq(onset) | selected.family.eq('normal')]
            by_detector = {d:g.set_index(identity,drop=False).sort_index() for d,g in sub.groupby('detector')}
            for left,right in itertools.combinations(sorted(by_detector),2):
                a,b = by_detector[left],by_detector[right]
                assert a.index.equals(b.index)
                assert a[cell+['parent_id','onset']].equals(b[cell+['parent_id','onset']])
                wa,wb = a.alarm.ne(a.label).to_numpy(), b.alarm.ne(b.label).to_numpy()
                t = a[cell+['parent_id']].reset_index(drop=True)
                t['both_wrong']=wa & wb
                t['left_only_wrong']=wa & ~wb
                t['right_only_wrong']=~wa & wb
                t['neither_wrong']=~wa & ~wb
                for key,g in t.groupby(cell, dropna=False):
                    columns = ['both_wrong','left_only_wrong','right_only_wrong','neither_wrong']
                    means = g.groupby('parent_id')[columns].mean().mean()
                    r=dict(zip(cell,key),left=left,right=right,children=len(g),
                           unique_parents=g.parent_id.nunique(),onset=onset,seed_group=seed)
                    r.update({col:int(g[col].sum()) for col in columns})
                    r.update({'parent_mean_'+col:float(means[col]) for col in columns})
                    r['parent_mean_left_error']=float(means.both_wrong+means.left_only_wrong)
                    r['parent_mean_right_error']=float(means.both_wrong+means.right_only_wrong)
                    r['diagnostic_oracle_error']=float(means.both_wrong)
                    rows.append(r)
    return pd.DataFrame(rows), cell+['left','right','onset','seed_group']


def archives():
    rows=[]
    for manifest_path in sorted((ROOT/FINAL).rglob('*.parts/manifest.json')):
        path=str(manifest_path.relative_to(ROOT))
        manifest=json.loads(read(path).read_text())
        concatenation=[]
        for item in manifest['parts']:
            part=manifest_path.parent/item['name']
            payload=read(str(part.relative_to(ROOT))).read_bytes()
            assert len(payload)==item['bytes']
            assert hashlib.sha256(payload).hexdigest()==item['sha256']
            concatenation.append(payload)
        payload=b''.join(concatenation)
        target=manifest_path.parent.parent/manifest['filename']
        assert len(payload)==manifest['bytes']
        assert hashlib.sha256(payload).hexdigest()==manifest['sha256']
        assert payload==read(str(target.relative_to(ROOT))).read_bytes()
        rows.append(dict(file=str(target.relative_to(ROOT)),parts=len(concatenation),
                         bytes=len(payload),sha256=manifest['sha256']))
    return rows


def main():
    freeze_path = FINAL+'/freeze_manifest.json'
    manifest = json.loads(read(freeze_path).read_text())
    assert len(manifest['hashes']) == 114
    before = {p:digest(p) for p in manifest['hashes']}
    assert before == manifest['hashes'], 'frozen inputs changed before audit'
    CHECKS['frozen_inputs_before'] = len(before)
    CHECKS['freeze_manifest_sha256'] = digest(freeze_path)
    print('114 frozen input hashes verified before audit',flush=True)
    verdict = json.loads(read('results/g4/sequential_v3/development_verdict.json').read_text())
    assert verdict == manifest['development_verdict'] and verdict['verdict']=='REJECT'
    assert verdict['deployment_recommendation']=='retain original G3 B'
    man,parents = raw_parents()
    models = json.loads(read('results/g4/sequential_v3/models.json').read_text())
    assert set(models) == DETECTORS-{'B-MATCHED.s0'}
    assert all(set(m)=={'2','3','4'} for m in models.values())
    for key,fs in models.items():
        for n in NS:
            X = raw_features(parents['normal'], n)
            fit = X[:220]; fit=fit[np.isfinite(fit).all(1)]
            close('scaler_mu', fs[str(n)]['mu'], fit.mean(0))
            close('scaler_sd', fs[str(n)]['sd'], np.maximum(fit.std(0, ddof=1),1e-8))
            if key.startswith('SYN-H'):
                assert fs[str(n)]['bias_weights'] is None
                encoder = models['SYN-OVCE.s'+key.rsplit('.s',1)[1]][str(n)]['weights'][:2]
                assert fs[str(n)]['weights'][:2] == encoder
    meta = pd.read_csv(read('data/generated/prefix_v1/locked_metadata.csv'))
    with np.load(read('data/generated/prefix_v1/locked_prefixes.npz'), allow_pickle=False) as payload:
        values = payload['signals'].copy()
    assert len(meta)==2419 and values.shape==(2419,4,3)
    assert meta.case_id.is_unique and meta.role.eq('locked').all()
    assert meta.parent_burst.between(412,471).all() and meta.parent_id.nunique()==59
    assert all(json.loads(x)==[] for x in meta.donor_ids)
    assert meta.source_recording.eq('normal').all() and meta.original_label.eq(0).all()
    assert meta.generated_label.eq(meta.card_id.ne('SC-P03').astype(int)).all()
    assert set(meta.parent_burst)=={b for b in range(412,472) if len(parents['normal'][b])>=4}
    for key,g in meta.groupby(['family','severity','onset']):
        assert g.parent_id.nunique()==59 and len(g)==59*(1 if key[0]=='all_channel_gain' else 2)
    CHECKS['locked_generated_children'] = len(meta)
    CHECKS['locked_generated_unique_parents'] = meta.parent_id.nunique()
    rawX = {rec:{n:raw_features(pp,n) for n in NS} for rec,pp in parents.items()}
    genX = {n:features(values,n) for n in NS}
    normal_meta = man[man.recording.eq('normal')].sort_values('burst')
    abnormal_meta = man[man.recording.eq('abnormal')].sort_values('burst')
    scores = {}
    logits = {}
    for detector in sorted(DETECTORS):
        ss={};zz={}
        for n in NS:
            for rec, X in [('normal',rawX['normal'][n]),('abnormal',rawX['abnormal'][n]),('generated',genX[n])]:
                if detector=='B-MATCHED.s0':
                    fit=rawX['normal'][n][:220];fit=fit[np.isfinite(fit).all(1)]
                    mu,sd=fit.mean(0),fit.std(0,ddof=1)
                    Z=(fit-mu)/sd;center=Z.mean(0)
                    precision=np.linalg.pinv(np.cov(Z,rowvar=False,ddof=1),rcond=1e-10,hermitian=True)
                    scaled=(X-mu)/sd-center
                    s=np.einsum('ij,jk,ik->i',scaled,precision,scaled)
                else:
                    z=infer(models[detector][str(n)],X)
                    assert np.isfinite(z[np.isfinite(X).all(1)]).all()
                    zz[(rec,n)]=z;s=expit(z)
                ss[(rec,n)]=s
        scores[detector]=ss;logits[detector]=zz
    thresholds = pd.read_csv(read(FINAL+'/thresholds.csv'))
    assert len(thresholds)==124 and not thresholds.duplicated(['scope','detector','seed','budget']).any()
    trace_map = {}
    achieved=[]
    for r in thresholds.itertuples():
        detector=f'{r.detector}.s{r.seed}'
        bounds=(352,412) if r.scope=='locked_synthetic' else (352,472)
        cap=(0 if r.budget==1 else 3) if r.scope=='locked_synthetic' else r.budget
        assert r.denominator==bounds[1]-bounds[0] and r.actual_cap==cap
        assert r.descent_order=='desc_N_to_2'
        S=np.column_stack([scores[detector][('normal',n)][slice(*bounds)] for n in NS])
        expected=calibration(S,cap)
        close('threshold_trace_full_precision',[json.loads(r.thresholds_full_precision)[str(n)] for n in NS],expected['thresholds'])
        close('threshold_trace_shared_q',r.shared_q,expected['q'])
        close('threshold_trace_initial',[json.loads(r.shared_q_thresholds)[str(n)] for n in NS],expected['initial'])
        assert json.loads(r.ranks_lowered)=={str(n):int(expected['ranks'][j]) for j,n in enumerate(NS)}
        assert r.achieved==expected['achieved'] and r.shared_q_val_alarms==expected['initial_count']
        trace_map[(r.scope,detector,r.budget)]=expected['thresholds']
        achieved.append(dict(scope=r.scope,detector=detector,budget=r.budget,cap=cap,achieved=r.achieved,exposure=r.denominator))
    CHECKS['calibration_cap_rows'] = len(achieved)
    print('31 detector identities and124 independent calibration traces verified',flush=True)
    all_p={};loss_rows=[];metric_rows=[];timing_rows=[]
    for scope,bounds,source,trace_scope in [('locked',(412,471),'normal352_411_only','locked_synthetic'),
                                          ('retrospective',(472,598),'original_normal352_471','retrospective_real')]:
        p=pd.read_csv(read(FINAL+'/'+scope+'/predictions.csv.gz'))
        assert set(p.detector)==DETECTORS
        assert not p.duplicated(['detector','case_id','prefix','budget','policy']).any()
        assert set(p.policy)=={'sequential'} and set(p.role)=={scope}
        assert p.config_hash.eq(digest('configs/prefix_sequential_v2.json')).all()
        assert set(p.threshold_source)=={source}
        normal=normal_meta[normal_meta.burst.between(*bounds)]
        raw_meta=pd.DataFrame(dict(case_id=normal.burst_id,parent_id=normal.burst_id,
            evidence='supplied_real',family='normal',severity=0.,role=scope,label=0,onset=1,rec='normal',row=normal.burst))
        if scope=='locked':
            child=meta[['case_id','parent_id','evidence_class','family','severity','generated_label','onset']].rename(
                columns={'evidence_class':'evidence','generated_label':'label'}).assign(role=scope,rec='generated',row=np.arange(len(meta)))
        else:
            child=pd.DataFrame(dict(case_id=abnormal_meta.burst_id,parent_id=abnormal_meta.burst_id,
                evidence='supplied_real',family='abnormal',severity=0.,role=scope,label=1,onset=1,rec='abnormal',row=abnormal_meta.burst))
        expected_meta=pd.concat([raw_meta,child],ignore_index=True).set_index('case_id')
        assert set(p.case_id)==set(expected_meta.index)
        assert len(p)==len(expected_meta)*31*3*2
        CHECKS[scope+'_prediction_rows']=len(p)
        CHECKS[scope+'_cases_per_detector']=len(expected_meta)
        CHECKS[scope+'_all_normal_parents']=len(normal)
        for (detector,seed,n,budget),g in p.groupby(['detector','seed','prefix','budget']):
            g=g.set_index('case_id').sort_index();mm=expected_meta.loc[g.index]
            assert len(g)==len(expected_meta)
            assert int(detector.rsplit('.s',1)[1])==seed
            for col in ['parent_id','evidence','family','severity','role','label','onset']:
                assert np.array_equal(g[col].to_numpy(),mm[col].to_numpy()), (scope,detector,col)
            S=np.column_stack([[scores[detector][(r.rec,k)][r.row] for r in mm.itertuples()] for k in NS])
            thr=trace_map[(trace_scope,detector,budget)]
            close('published_score',g.score,S[:,n-2])
            close('published_threshold',g.threshold,np.full(len(g),thr[n-2]))
            hit=np.isfinite(S[:,:n-1]) & (S[:,:n-1]>thr[:n-1])
            alarm=hit.any(1)
            first=np.where(alarm,np.argmax(hit,axis=1)+2,np.nan)
            abstain=~np.isfinite(S[:,:n-1]).any(1)
            assert np.array_equal(g.alarm.to_numpy(),alarm.astype(int))
            close('first_alarm_prefix',g.first_alarm_prefix,first)
            assert np.array_equal(g.abstain.to_numpy(),abstain.astype(int))
            visibility=np.ones(len(g),bool)
            if scope=='locked':
                for ix,r in enumerate(mm.itertuples()):
                    if r.rec=='generated':
                        parent=parents['normal'][int(meta.iloc[r.row].parent_burst)][:n]
                        visibility[ix]=bool(r.label==1 and np.any(values[r.row,:n]!=parent))
            assert np.array_equal(g.prefix_visible.to_numpy(),visibility), (scope,detector,n,budget,
                g.index[g.prefix_visible.to_numpy()!=visibility].tolist()[:5])
            if detector=='B-MATCHED.s0':
                assert g.probability.isna().all()
                assert g.probability_target.eq('undefined_diagnostic_B_score').all()
            else:
                close('published_probability',g.probability,S[:,n-2])
                assert g.probability_target.eq('detector_specific_training_objective').all()
                ng=g[g.family.eq('normal')];rawids=normal.burst.to_numpy(int)
                z=logits[detector][('normal',n)][rawids]
                finite=np.isfinite(z)
                ids=set(normal.loc[finite,'burst_id'])
                assert set(ng.loc[ng.probability.notna()].index)==ids
                loss_rows.append(dict(scope=scope,detector=detector,seed=seed,prefix=n,budget=budget,
                    normal_parents=len(ng),loss_parents=int(finite.sum()),undefined_probability=int((~finite).sum()),
                    normal_BCE=float(np.logaddexp(0,z[finite]).mean()),normal_Brier=float((expit(z[finite])**2).mean()),
                    alarms=int(ng.alarm.sum()),abstentions=int(ng.abstain.sum())))
            if scope=='retrospective':
                positive=g.label.eq(1);tp=int(g.loc[positive,'alarm'].sum());fp=int(g.loc[~positive,'alarm'].sum())
                fn=int(positive.sum())-tp;tn=int((~positive).sum())-fp
                metric_rows.append(dict(detector=detector,seed=seed,prefix=n,budget=budget,
                    TP=tp,FP=fp,FN=fn,TN=tn,F1=2*tp/(2*tp+fp+fn) if tp else 0.,abstentions=int(g.abstain.sum())))
                if n==4:
                    ap=g[positive]
                    timing_rows.append(dict(detector=detector,seed=seed,budget=budget,abnormal_bursts=len(ap),
                        first_n2=int(ap.first_alarm_prefix.eq(2).sum()),first_n3=int(ap.first_alarm_prefix.eq(3).sum()),
                        first_n4=int(ap.first_alarm_prefix.eq(4).sum()),missed=int((1-ap.alarm).sum())))
        result,keys=summaries(p)
        published=pd.read_csv(read(FINAL+'/'+scope+'/results.csv'))
        compare_table(scope+'_results',published,result,keys,[c for c in result if c not in keys])
        print(scope+' complete case metadata, inference, sequential decisions and grouped results verified',flush=True)
        pair,keys=paired(p)
        published=pd.read_csv(read(FINAL+'/'+scope+'/paired_errors.csv'))
        compare_table(scope+'_paired_errors',published,pair,keys,[c for c in pair if c not in keys])
        print(scope+' all paired cells verified',flush=True)
        common=pd.read_csv(read(FINAL+'/'+scope+'/normal_loss_common_ids.csv'))
        for n in NS:
            assert set(common[common.prefix.eq(n)].case_id)==set(normal.loc[
                [len(parents['normal'][b])>=n for b in normal.burst],'burst_id'])
        all_p[scope]=p
    loss=pd.DataFrame(loss_rows)
    published=pd.read_csv(read(FINAL+'/normal_loss.csv'))
    keys=['scope','detector','seed','prefix','budget']
    compare_table('normal_loss',published,loss,keys,[c for c in loss if c not in keys])
    metrics=pd.DataFrame(metric_rows)
    compare_table('retrospective_metrics',pd.read_csv(read(FINAL+'/retrospective_metrics.csv')),metrics,
                  ['detector','seed','prefix','budget'],['TP','FP','FN','TN','F1','abstentions'])
    timing=pd.DataFrame(timing_rows)
    compare_table('first_alarm_distribution',pd.read_csv(read(FINAL+'/first_alarm_distribution.csv')),timing,
                  ['detector','seed','budget'],['abnormal_bursts','first_n2','first_n3','first_n4','missed'])
    coverage=[]
    for scope,p in all_p.items():
        for key,g in p[p.family.eq('normal')].groupby(['detector','seed','prefix','budget']):
            missing=g.probability.isna()
            coverage.append(dict(zip(['detector','seed','prefix','budget'],key),scope=scope,
                normal_parents=len(g),finite_probability_parents=int((~missing).sum()),undefined_probability=int(missing.sum()),
                alarms=int(g.alarm.sum()),alarming_with_undefined_point_probability=int((g.alarm.eq(1)&missing).sum()),
                abstentions=int(g.abstain.sum())))
    coverage=pd.DataFrame(coverage)
    pub=pd.read_csv(read(FINAL+'/normal_probability_coverage.csv'))
    pub=pub[pub.scope.isin(['locked','retrospective'])]
    keys=['scope','detector','seed','prefix','budget']
    compare_table('final_normal_probability_coverage',pub,coverage,keys,[c for c in coverage if c not in keys])
    lp=all_p['locked'];absent=lp[lp.label.eq(1)&~lp.prefix_visible]
    diagnostics=[]
    keys=['detector','seed','family','severity','prefix','budget','onset']
    for key,g in absent.groupby(keys,dropna=False):
        pp=g.groupby('parent_id').alarm.mean()
        diagnostics.append(dict(zip(keys,key),scope='locked',children=len(g),unique_parents=len(pp),
                           alarms=int(g.alarm.sum()),parent_mean_alarm=float(pp.mean())))
    pub=pd.read_csv(read(FINAL+'/onset_absent_alarm_diagnostics.csv'))
    pub=pub[pub.scope.eq('locked')]
    compare_table('locked_onset_absent_alarms',pub,pd.DataFrame(diagnostics),['scope']+keys,
                  ['children','unique_parents','alarms','parent_mean_alarm'])
    # Independent seed means/sample SD for final headline summary tables.
    loss['mode']=loss.detector.str.replace(r'\.s[0-9]+$','',regex=True)
    means=loss.groupby(['scope','mode','prefix','budget']).agg(
        normal_BCE_mean=('normal_BCE','mean'),normal_BCE_sd=('normal_BCE','std'),
        normal_Brier_mean=('normal_Brier','mean'),normal_Brier_sd=('normal_Brier','std'),
        alarms_mean=('alarms','mean'),alarms_sd=('alarms','std'),
        loss_parents=('loss_parents','first'),all_normal_parents=('normal_parents','first')).reset_index()
    pub=pd.read_csv(read(FINAL+'/normal_loss_summary.csv'));pub=pub[pub.scope.isin(['locked','retrospective'])]
    compare_table('final_normal_loss_summary',pub,means,['scope','mode','prefix','budget'],
                  [c for c in means if c not in ['scope','mode','prefix','budget']])
    metrics['mode']=metrics.detector.str.replace(r'\.s[0-9]+$','',regex=True)
    rms=metrics.groupby(['mode','prefix','budget']).agg(
        TP_mean=('TP','mean'),TP_sd=('TP','std'),FP_mean=('FP','mean'),FP_sd=('FP','std'),
        FN_mean=('FN','mean'),TN_mean=('TN','mean'),F1_mean=('F1','mean'),F1_sd=('F1','std'),
        abstentions_mean=('abstentions','mean')).reset_index()
    compare_table('retrospective_summary',pd.read_csv(read(FINAL+'/retrospective_summary.csv')),rms,
                  ['mode','prefix','budget'],[c for c in rms if c not in ['mode','prefix','budget']])
    after={p:digest(p) for p in manifest['hashes']}
    assert after==before==manifest['hashes'], 'frozen inputs changed during audit'
    CHECKS['frozen_inputs_after']=len(after)
    CHECKS['all_checks_pass']=True
    CHECKS['normal_loss_cohort_sizes']=loss[['scope','prefix','normal_parents','loss_parents']].drop_duplicates().to_dict('records')
    n4=means[means.prefix.eq(4)&means.budget.eq(1)]
    CHECKS['normal_loss_n4_budget1']=n4.to_dict('records')
    CHECKS['retrospective_n4_metrics']=metrics[metrics.prefix.eq(4)].drop(columns='mode').to_dict('records')
    CHECKS['first_alarm_distributions']=timing.to_dict('records')
    CHECKS['all_calibration_caps']=achieved
    CHECKS['archive_reconstructions']=archives()
    final_artifacts={str(p.relative_to(ROOT)):digest(str(p.relative_to(ROOT)))
        for p in (ROOT/FINAL).rglob('*') if p.is_file()}
    result=dict(target='EXP-016 final_v3',verdict='SUPPORTED for fixed-candidate arithmetic characterization only',
        checks=CHECKS,max_absolute_numeric_errors=MAX_ERROR,
        accessed_input_hashes={p:digest(p) for p in sorted(ACCESSED)},
        frozen_inputs_before=before,frozen_inputs_after=after,final_artifact_hashes=final_artifacts,
        boundaries=['Common mandatory canonicalizer only; no producer inference/evaluation imports or calls.',
            'No tuning, training, candidate selection, producer changes or Git writes.',
            'Registered G4 REJECT and original G3 B fallback retained.',
            'Matched B uses 0-219 train normals and is a score-only diagnostic without Platt.',
            'One already-consumed abnormal recording; 21 bursts are not independent failures.',
            'Synthetic objective sigmoid is not calibrated field health probability.',
            'Lead-owned notebook fresh-copy reproducibility result is outside this audit.'])
    OUT.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print(json.dumps(dict(checks={k:v for k,v in CHECKS.items() if not isinstance(v,list)},
                          max_absolute_numeric_errors=MAX_ERROR),default=str))


if __name__=='__main__':
    main()
