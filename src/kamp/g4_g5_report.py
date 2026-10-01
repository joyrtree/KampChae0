"""Read fixed G4/G5 outputs; produce tables without fitting or selection."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from kamp.data_audit import ROOT
from kamp.g4_g5_run import OUT, FINAL
from kamp.normal_loss_readout import summarize


def markdown_table(frame):
    def cell(value):
        if isinstance(value, (float, np.floating)):
            return '' if not np.isfinite(value) else f'{value:.6g}'
        return str(value).replace('|', '\\|')
    rows = ['| ' + ' | '.join(map(str, frame.columns)) + ' |',
            '| ' + ' | '.join(['---'] * len(frame.columns)) + ' |']
    rows.extend('| ' + ' | '.join(cell(v) for v in row) + ' |'
                for row in frame.itertuples(index=False, name=None))
    return '\n'.join(rows)


def recovery_comparison(loss):
    old = json.loads((ROOT/'research/checkpoints/2026-10-02_controls_observation_partial.json').read_text())
    n4 = loss[loss.prefix.eq(4) & loss.budget.eq(1)]
    means = n4.groupby(['scope', 'mode']).agg(BCE=('normal_BCE', 'mean'), alarms=('alarms', 'mean'))
    rows = []
    for statistic, field in [('normal_BCE_n4_mean', 'BCE'), ('alarms_n4_budget1_mean', 'alarms')]:
        for scope, modes in old[statistic].items():
            for mode, observed in modes.items():
                actual = float(means.loc[(scope, mode), field])
                rows.append(dict(scope=scope, mode=mode, statistic=statistic,
                                 preserved_rounded=observed, rerun=actual,
                                 agrees_with_rounded_observation=abs(actual-observed) <= 5e-7))
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT/'controls_recovery_comparison.csv', index=False, float_format='%.12g')
    return frame


def normal_alarm_fixes():
    from scipy.stats import spearmanr
    rows=[]
    for scope,path in [('primary',OUT),('forward',OUT/'controls'/'forward'),('reverse',OUT/'controls'/'reverse')]:
        selected=[]
        for chunk in pd.read_csv(path/'predictions.csv.gz', usecols=['detector','case_id','family','prefix',
                'budget','alarm','score'], chunksize=100000):
            selected.append(chunk[chunk.family.eq('normal') & chunk.prefix.eq(4) & chunk.budget.eq(1)])
        q=pd.concat(selected,ignore_index=True)
        for seed in (0,1,2):
            a=q[q.detector.eq(f'SYN-HCAP.s{seed}')].set_index('case_id')
            b=q[q.detector.eq(f'SYN-HSEQ.s{seed}')].set_index('case_id').loc[a.index]
            ok=a.score.notna() & b.score.notna()
            rows.append(dict(scope=scope,seed=seed,normal_parents=len(a),finite_scores=int(ok.sum()),
                HCAP_alarms=int(a.alarm.sum()),HSEQ_alarms=int(b.alarm.sum()),
                fixed=int((a.alarm.eq(1)&b.alarm.eq(0)).sum()),broken=int((a.alarm.eq(0)&b.alarm.eq(1)).sum()),
                score_rank_spearman=float(spearmanr(a.loc[ok,'score'],b.loc[ok,'score']).statistic)))
    pd.DataFrame(rows).to_csv(OUT/'posthoc_normal_alarm_fixes.csv',index=False,float_format='%.12g')


def probability_coverage():
    rows=[]
    for scope,path in [('primary',OUT),('forward',OUT/'controls'/'forward'),
            ('reverse',OUT/'controls'/'reverse'),('locked',FINAL/'locked'),
            ('retrospective',FINAL/'retrospective')]:
        kept=[]
        for chunk in pd.read_csv(path/'predictions.csv.gz',usecols=['detector','seed','family',
                'prefix','budget','probability','alarm','abstain'],chunksize=100000):
            kept.append(chunk[chunk.family.eq('normal')])
        normal=pd.concat(kept,ignore_index=True)
        for key,g in normal.groupby(['detector','seed','prefix','budget']):
            missing=g.probability.isna()
            rows.append(dict(scope=scope,**dict(zip(['detector','seed','prefix','budget'],key)),
                normal_parents=len(g),finite_probability_parents=int((~missing).sum()),
                undefined_probability=int(missing.sum()),alarms=int(g.alarm.sum()),
                alarming_with_undefined_point_probability=int((g.alarm.eq(1)&missing).sum()),
                abstentions=int(g.abstain.sum())))
    pd.DataFrame(rows).to_csv(FINAL/'normal_probability_coverage.csv',index=False)


def generate():
    from kamp.artifact_storage import restore_all
    restore_all(ROOT/'results')
    verdict = json.loads((OUT/'development_verdict.json').read_text())
    loss = pd.read_csv(OUT/'normal_loss_priority.csv')
    loss['mode'] = loss.detector.str.replace(r'\.s[0-9]+$', '', regex=True)
    recovered = recovery_comparison(loss)
    normal_alarm_fixes()
    probability_coverage()
    final_loss = pd.concat([
        summarize(FINAL/'locked', 'locked', model_out=OUT, evaluation_range=(412, 471)),
        summarize(FINAL/'retrospective', 'retrospective', model_out=OUT, evaluation_range=(472, 598))
    ], ignore_index=True)
    final_loss.to_csv(FINAL/'normal_loss.csv', index=False, float_format='%.12g')
    final_loss['mode'] = final_loss.detector.str.replace(r'\.s[0-9]+$', '', regex=True)
    combined = pd.concat([loss, final_loss], ignore_index=True)
    summary = combined.groupby(['scope', 'mode', 'prefix', 'budget']).agg(
        normal_BCE_mean=('normal_BCE', 'mean'), normal_BCE_sd=('normal_BCE', 'std'),
        normal_Brier_mean=('normal_Brier', 'mean'), normal_Brier_sd=('normal_Brier', 'std'),
        alarms_mean=('alarms', 'mean'), alarms_sd=('alarms', 'std'),
        loss_parents=('loss_parents', 'first'), all_normal_parents=('normal_parents', 'first')).reset_index()
    summary.to_csv(FINAL/'normal_loss_summary.csv', index=False, float_format='%.12g')

    retro = pd.read_csv(FINAL/'retrospective_metrics.csv')
    retro['mode'] = retro.detector.str.replace(r'\.s[0-9]+$', '', regex=True)
    rm = retro.groupby(['mode', 'prefix', 'budget']).agg(
        TP_mean=('TP', 'mean'), TP_sd=('TP', 'std'), FP_mean=('FP', 'mean'), FP_sd=('FP', 'std'),
        FN_mean=('FN', 'mean'), TN_mean=('TN', 'mean'), F1_mean=('F1', 'mean'), F1_sd=('F1', 'std'),
        abstentions_mean=('abstentions', 'mean')).reset_index()
    rm.to_csv(FINAL/'retrospective_summary.csv', index=False, float_format='%.12g')

    p = pd.read_csv(FINAL/'retrospective'/'predictions.csv.gz')
    timing = []
    for (detector, seed, budget), g in p[p.prefix.eq(4) & p.label.eq(1)].groupby(['detector','seed','budget']):
        first = g.first_alarm_prefix
        timing.append(dict(detector=detector, seed=seed, budget=budget, abnormal_bursts=len(g),
                           first_n2=int(first.eq(2).sum()), first_n3=int(first.eq(3).sum()),
                           first_n4=int(first.eq(4).sum()), missed=int((1-g.alarm).sum())))
    pd.DataFrame(timing).to_csv(FINAL/'first_alarm_distribution.csv', index=False)

    diagnostics = []
    for scope, path in [('primary', OUT), ('forward', OUT/'controls'/'forward'),
                        ('reverse', OUT/'controls'/'reverse'), ('locked', FINAL/'locked')]:
        kept=[]
        for chunk in pd.read_csv(path/'predictions.csv.gz', usecols=['detector','seed','family','severity',
             'parent_id','prefix','budget','onset','label','alarm','prefix_visible'],chunksize=100000):
            kept.append(chunk[chunk.label.eq(1) & chunk.prefix_visible.isin([False, 0, 'False', 'false'])])
        absent=pd.concat(kept,ignore_index=True)
        keys = ['detector','seed','family','severity','prefix','budget','onset']
        for key, g in absent.groupby(keys, dropna=False):
            per_parent = g.groupby('parent_id').alarm.mean()
            diagnostics.append(dict(scope=scope, **dict(zip(keys, key)), children=len(g),
                                    unique_parents=len(per_parent), alarms=int(g.alarm.sum()),
                                    parent_mean_alarm=float(per_parent.mean())))
    pd.DataFrame(diagnostics).to_csv(FINAL/'onset_absent_alarm_diagnostics.csv', index=False, float_format='%.12g')
    caps = pd.read_csv(FINAL/'thresholds.csv')
    if not (caps.achieved <= caps.actual_cap).all():
        raise AssertionError('final full-policy calibration cap exceeded')

    selected = summary[summary.prefix.eq(4) & summary.budget.eq(1) &
                       summary['mode'].isin(['SYN-HCAP','SYN-HINF','SYN-HSEQ','SYN-HMORE'])]
    text = '# G4/G5 source-backed sequential study — completed execution\n\n'
    text += f'Original registered G4 verdict: **{verdict["verdict"]}**. The later normal-loss preference is post-observation. '
    text += 'The submission fallback remains original G3 B. G5 is a fixed-candidate characterization, not a new selection round.\n\n'
    text += 'Actual-normal loss: seed mean/sample SD; common finite causal-prefix cases for BCE/Brier, all parents for alarms. '
    text += 'Synthetic-objective sigmoids are not calibrated field-health probabilities.\n\n'
    text += markdown_table(selected[['scope','mode','normal_BCE_mean','normal_BCE_sd',
                                    'alarms_mean','loss_parents','all_normal_parents']]) + '\n\n'
    text += 'Retrospective n4 metrics: one abnormal recording, 21 bursts; normal exposure is 127 bursts. '
    text += 'Matched B uses the new 0–219 fit subset and is distinct from original G3 B.\n\n'
    text += markdown_table(rm[rm.prefix.eq(4)][['mode','budget','TP_mean','FP_mean','FN_mean','F1_mean','F1_sd']]) + '\n\n'
    text += 'BCE reductions do not establish fewer thresholded alarms or unique failure-teacher utility. '
    text += 'Compare HSEQ to HINF, HCAP, shuffled targeting and the extra-normal HMORE rival; preserve all failures in acceptance_checks.csv. '
    text += 'Normal-only risk is a local guidance objective. Weak/held-family safeguards and both chronological directions remain separate checks.\n\n'
    text += 'An earlier n2/n3 alarm can coexist with an undefined n4 probability. All such alarms remain in the full-policy denominator; '
    text += 'normal_probability_coverage.csv records them explicitly. Finite-cohort loss does not close the original probability-coverage issue '
    text += 'or certify the probability-model rubric row. Matched B is a score-only diagnostic here.\n\n'
    text += f'All {len(recovered)} preserved rounded chronological observations agree with the rerun: '
    text += f'{bool(recovered.agrees_with_rounded_observation.all())}. This is numerical summary agreement, not byte recovery of lost models.\n\n'
    text += 'First n2/n3/n4 alarms occur after 0.1/0.2/0.3 seconds of burst observation; actual physical failure onset is unavailable. '
    text += 'Synthetic positives implement hypotheses, not validated physical faults. Signal change is necessary for observability and does not prove detectability. '
    text += 'Supplied-real evaluation was already consumed during prior design and remains retrospective/date-confounded. '
    text += 'Three fitted prefix heads form one sequential policy; the final H* heads have no teacher in inference. '
    text += 'Only the declared original source functions are reused, not three complete published models.\n\n'
    text += 'Reproduction: notebooks/G4_G5_RUN_ALL.ipynb; configs/paper_sources.json; requirements_g4_g5.txt. '
    text += 'Independent audit and next-step proposal are separate artifacts. Execution is not human gate acceptance.\n'
    path = ROOT/'research/gates/G4_G5_2026-10-02_execution.md'
    path.write_text(text)
    return path


if __name__ == '__main__':
    print(generate())
