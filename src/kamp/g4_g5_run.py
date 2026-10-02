"""Bounded source-backed G4/G5 run; separate correction, controls and final read."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import time

import numpy as np
import pandas as pd

from kamp.data_audit import ROOT
from kamp.prefix_study import raw_frames,normalize_metadata,evaluate,save_models,save_csv_gz,score_raw,score_generated,long_predictions,grouped_results,NS
from kamp.prefix_sequential import train_sequential,load_models,HEAD_MODES
from kamp.source_training import train_source_models
from kamp.paper_code import prepare_sources
from kamp.synth.prefix_scenarios import load_cases,generate_for_parents
from kamp.exp003b_r2_table_revised import fit_policy_amended

CONFIG=ROOT/'configs'/'prefix_sequential_v2.json'
OUT=ROOT/'results'/'g4'/'sequential_v3'
FINAL=ROOT/'results'/'g5'/'final_v3'


def config_hash():return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def threshold_trace(fit):
    """Preserve exact full-policy calibration steps before CSV rounding."""
    return dict(descent_order=fit['descent_order'],shared_q=fit['shared_q'],
        shared_q_val_alarms=fit['shared_q_val_alarms'],
        shared_q_thresholds=json.dumps(fit['shared_q_thresholds'],sort_keys=True),
        ranks_lowered=json.dumps(fit['ranks_lowered'],sort_keys=True),
        thresholds_full_precision=json.dumps(fit['thresholds'],sort_keys=True))


def save_training(out,models,hist,audit,cells,convergence,scope):
    out.mkdir(parents=True,exist_ok=True)
    save_models(models,out/'models.json')
    hist.to_csv(out/'training_history.csv',index=False,float_format='%.12g')
    save_csv_gz(audit,out/'training_weights.csv.gz')
    cells.to_csv(out/'cell_guard.csv',index=False,float_format='%.12g')
    convergence.to_csv(out/'head_convergence.csv',index=False,float_format='%.12g')
    (out/'scope.json').write_text(json.dumps(dict(config_hash=config_hash(),**scope),indent=2)+'\n')


def run_correction():
    start=time.time();_,frames=raw_frames()
    mt,vt=load_cases('train');mt=normalize_metadata(mt)
    base,hist=train_source_models(frames,mt,vt)
    heads,audit,cells,convergence=train_sequential(base,frames,mt,vt)
    models={**base,**heads}
    # Save completed training before any larger evaluation materialization.
    save_training(OUT,models,hist,audit,cells,convergence,{'phase':'development','fit':[0,219],
                    'reference':[220,285],'evaluation':[286,351],'threshold':[352,411]})
    print('TRAINING ARTIFACTS SAVED',flush=True)
    md,vd=load_cases('dev');md=normalize_metadata(md)
    keep=md.parent_burst.between(286,351).to_numpy()
    evaluate(models,frames,md.loc[keep].reset_index(drop=True),vd[keep],outdir=OUT,report_range=(286,351),config_hash=config_hash())
    (OUT/'source_checks.json').write_text(json.dumps(prepare_sources(),indent=2)+'\n')
    (OUT/'runtime.json').write_text(json.dumps({'seconds':time.time()-start,'phase':'correction'},indent=2)+'\n')
    print('CORRECTION CLOSED',flush=True)
    return models


def run_controls(control=None):
    _,frames=raw_frames();cfg=json.loads(CONFIG.read_text());outputs=[]
    if control is not None and control not in cfg['controls']:
        raise ValueError('unknown registered chronological control: '+str(control))
    for name,scope in cfg['controls'].items():
        if control is not None and name!=control:continue
        out=OUT/'controls'/name;start=time.time()
        fit=range(scope['fit'][0],scope['fit'][1]+1)
        mt,vt,params=generate_for_parents(fit,fit);mt=normalize_metadata(mt)
        base,hist=train_source_models(frames,mt,vt,fit_range=tuple(scope['fit']))
        heads,audit,cells,convergence=train_sequential(base,frames,mt,vt,
            fit_range=tuple(scope['fit']),reference_range=tuple(scope['reference']))
        models={**base,**heads}
        save_training(out,models,hist,audit,cells,convergence,{'phase':'chronological_control',**scope})
        print(f'{name} TRAINING ARTIFACTS SAVED',flush=True)
        report=range(scope['evaluation'][0],scope['evaluation'][1]+1)
        md,vd,_=generate_for_parents(fit,report,include_held=True)
        md=normalize_metadata(md);md['role']='development'
        evaluate(models,frames,md,vd,bounds=tuple(scope['threshold']),outdir=out,
                 report_range=tuple(scope['evaluation']),config_hash=config_hash())
        (out/'generator_parameters.json').write_text(json.dumps(params,indent=2)+'\n')
        (out/'runtime.json').write_text(json.dumps({'seconds':time.time()-start},indent=2)+'\n')
        outputs.append(name)
    print('CONTROLS CLOSED',flush=True)
    return outputs


def acceptance(results,control=False):
    """Registered per-cell checks on parent-then-seed means, never child pooling."""
    full=results.copy()
    full['mode']=full.detector.str.replace(r'\.s[0-9]+$','',regex=True)
    required=['SYN-OCE','SYN-OVCE','SYN-OLFF']+list(HEAD_MODES)
    grid=[]
    for family in ('AI2_constant_shift','AI1_constant_shift'):
        grid.extend((family,s,1,onset) for s in (.25,.5,1.,2.) for onset in (1,3))
    grid.extend(('AI0_localized_sample3_shift',s,1,3) for s in (.25,.5,1.,2.))
    grid.extend([('all_channel_gain',.02,0,1),('normal',0.,0,1)])
    coverage=['family','severity','label','onset','prefix','budget']
    expected={(family,s,label,onset,n,b) for family,s,label,onset in grid for n in NS for b in (1,6)}
    for mode in required:
        got=full[full['mode'].eq(mode)]
        if set(got.seed)!=set((0,1,2)):raise ValueError('missing stochastic seed coverage: '+mode)
        for seed in (0,1,2):
            g=got[got.seed.eq(seed)]
            identities=list(g[coverage].itertuples(index=False,name=None))
            if len(identities)!=len(set(identities)) or set(identities)!=expected:
                raise ValueError('missing/duplicated required target/counter grid: '+mode)
            if not np.isfinite(g.parent_mean_alarm).all() or not g.parent_mean_alarm.between(0,1).all():
                raise ValueError('undefined acceptance rate')
            if (g[['children','unique_parents']]<=0).any().any():raise ValueError('empty acceptance exposure')
    grouped=full[full['mode'].isin(required)].groupby(coverage)
    if (grouped.children.nunique()!=1).any() or (grouped.unique_parents.nunique()!=1).any():
        raise ValueError('mismatched detector/seed exposure')
    r=full[full.prefix.eq(4)].copy()
    r['mode']=r.detector.str.replace(r'\.s[0-9]+$','',regex=True)
    keys=['family','severity','budget','label','onset']
    means=r.groupby(['mode']+keys,dropna=False).parent_mean_alarm.mean().reset_index()
    target=means[means['mode'].eq('SYN-HSEQ')].set_index(keys).parent_mean_alarm
    rivals=['SYN-HCAP','SYN-HFAIL','SYN-HINF','SYN-HSHUFF','SYN-HMORE','SYN-OVCE']
    checks=[]
    for rival in rivals:
        rr=means[means['mode'].eq(rival)].set_index(keys).parent_mean_alarm
        for key,value in target.items():
            family,severity,budget,label,onset=key
            detection=(family in {'AI2_constant_shift','AI1_constant_shift'} and onset==1 and severity in {.25,.5,1.,2.}) or family=='AI0_localized_sample3_shift'
            normal=family=='normal';counter=family=='all_channel_gain'
            if not(detection or normal or counter):continue
            old=float(rr.loc[key]);delta=float(value-old)
            passed=delta>=-.02-1e-12 if detection else delta<=1e-12
            check='weak_or_counter_detection' if detection else 'normal_risk_nonincrease'
            checks.append(dict(rival=rival,family=family,severity=severity,budget=budget,onset=onset,
                check=check,hseq=float(value),rival_rate=old,delta=delta,passed=bool(passed),control=control))
    table=pd.DataFrame(checks)
    # Primary gain requires strictly fewer evaluation-normal alarms at BOTH budgets.
    benefit=True
    for rival in rivals:
        normals=table[table.rival.eq(rival)&table.family.eq('normal')]
        benefit=benefit and len(normals)==2 and bool((normals.delta<-1e-12).all())
    constraints=bool(table.passed.all())
    return table,{'constraints_pass':constraints,'strict_normal_benefit':bool(benefit),
                   'provisional_accept':bool(constraints and (control or benefit)),
                   'note':'No severity-search branch; use the predeclared strict-normal-gain route.'}


def paired(out,role):
    """Use the repository's shared helper with exact coverage; separate onsets."""
    from kamp.artifact_storage import restore_file
    restore_file(out/'predictions.csv.gz')
    spec=importlib.util.spec_from_file_location('shared_paired',ROOT/'scripts'/'g4_paired_errors.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    p=pd.read_csv(out/'predictions.csv.gz',usecols=list(module.REQUIRED)+['seed','onset']);all_rows=[]
    for seed in (0,1,2):
        keep=p.seed.eq(seed)|p.detector.eq('B-MATCHED.s0')
        selected=p[keep]
        for onset in (1,3):
            # Normal rows are common guards for each onset-specific comparison.
            subset=selected[selected.onset.eq(onset)|selected.family.eq('normal')].copy()
            if not len(subset):continue
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'predictions.csv';subset.to_csv(path,index=False)
                rows=module.analyze(path,role)
            for row in rows:row['onset']=onset;row['seed_group']=seed
            all_rows.extend(rows)
    pd.DataFrame(all_rows).to_csv(out/'paired_errors.csv',index=False,float_format='%.12g')
    return len(all_rows)


def close_development():
    summaries={};all_checks=[]
    for name,out in [('primary',OUT),('forward',OUT/'controls'/'forward'),('reverse',OUT/'controls'/'reverse')]:
        table,summary=acceptance(pd.read_csv(out/'results.csv'),control=name!='primary')
        table['scope']=name;all_checks.append(table);summaries[name]=summary
        paired(out,'development')
    checks=pd.concat(all_checks,ignore_index=True)
    checks.to_csv(OUT/'acceptance_checks.csv',index=False,float_format='%.12g')
    accepted=all(s['provisional_accept'] for s in summaries.values())
    summary={'scopes':summaries,'verdict':'ACCEPT' if accepted else 'REJECT',
        'deployment_recommendation':'SYN-HSEQ research candidate only' if accepted else 'retain original G3 B',
        'selection_uses_locked_or_report':False}
    (OUT/'development_verdict.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def development_archive_paths():
    paths=[OUT/'paired_errors.csv']
    for name in ('forward','reverse'):
        paths.extend(OUT/'controls'/name/filename for filename in
                     ('predictions.csv.gz','training_weights.csv.gz','paired_errors.csv'))
    return paths


def checkpoint_development_storage():
    from kamp.artifact_storage import archive_file,restore_file
    for path in development_archive_paths():
        restore_file(path)
        archive_file(path)


def freeze_final():
    verdict=json.loads((OUT/'development_verdict.json').read_text())
    paths=['configs/paper_sources.json','configs/prefix_sequential_v2.json','research/experiments/EXP-015/card.md',
           'src/kamp/paper_code.py','src/kamp/source_training.py','src/kamp/prefix_sequential.py','src/kamp/g4_g5_run.py',
           'results/g4/sequential_v3/models.json','results/g4/sequential_v3/development_verdict.json']
    # Include every executable/source and raw-input dependency, not just adapters.
    development_paths=[
        'configs/prefix_study_v1.json',
        'research/g4/scenarios/SC-P_v1.md',
        'research/g4/EXECUTION_SCOPE_2026-10-01.md',
        'research/reviews/G4_P_v1_design_review.md',
        'research/checkpoints/2026-10-02_controls_observation_partial.json',
        'research/experiments/EXP-013/card.md',
        'results/g3/exp004_scores.csv',
        'research/g4/AFTER_FAILURE_RESEARCH_2026-10-02.md',
        'research/reviews/EXP015_recovered_result_checks.py',
        'research/reviews/EXP015_recovered_artifact_audit.json',
        'research/checkpoints/2026-10-02_FINAL_READ_READINESS.md',
        'results/g4/sequential_v3/acceptance_checks.csv',
        'results/g4/sequential_v3/normal_loss_priority.csv',
        'results/g4/sequential_v3/normal_loss_priority_summary.csv',
        'results/g4/sequential_v3/sensitivity_seed_summary.csv',
        'results/g4/sequential_v3/posthoc_normal_alarm_fixes.csv']
    for directory in [OUT,OUT/'controls/forward',OUT/'controls/reverse']:
        development_paths.extend(str((directory/name).relative_to(ROOT))
            for name in ('models.json','scope.json','results.csv','thresholds.csv','head_convergence.csv','cell_guard.csv',
                         'predictions.csv.gz','training_weights.csv.gz','paired_errors.csv'))
    development_paths.append(str((OUT/'source_checks.json').relative_to(ROOT)))
    for name in ('forward','reverse'):
        development_paths.append(str((OUT/'controls'/name/'generator_parameters.json').relative_to(ROOT)))
    checkpoint_development_storage()
    development_paths.extend(str((Path(str(path)+'.parts')/'manifest.json').relative_to(ROOT))
                             for path in development_archive_paths())
    paths=sorted(set(paths+[
        str(p.relative_to(ROOT)) for p in (ROOT/'src'/'kamp').rglob('*.py')]+[
        str(p.relative_to(ROOT)) for p in (ROOT/'data'/'raw').rglob('*') if p.is_file()]+[
        'scripts/g4_paired_errors.py','research/experiments/EXP-016/card.md',
        'research/g4/OBJECTIVE_PRIORITY_2026-10-01.md',
        'data/processed/split_manifest_v1.csv',
        'notebooks/G4_G5_RUN_ALL.ipynb','requirements_g4_g5.txt','environment_g4_g5.yml',
        'data/generated/prefix_v1/config.json','data/generated/prefix_v1/scenario_manifest.json']+[
        str(p.relative_to(ROOT)) for p in (ROOT/'scripts').rglob('*.py')]+[
        str(p.relative_to(ROOT)) for p in (ROOT/'data'/'generated'/'prefix_v1').rglob('*')
        if p.is_file() and p.name not in {'construction_report.json'}]+development_paths))
    manifest={'experiment':'EXP-016','development_verdict':verdict,'all_fixed_candidates_read':True,
        'no_new_fit_or_selection_after_read':True,'real_status':'already-consumed retrospective one abnormal recording',
        'locked_synthetic_threshold':'normal352–411 only; locked parent labels not used for threshold',
        'retrospective_real_threshold':'original normal352–471 all120',
        'hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}
    FINAL.mkdir(parents=True,exist_ok=True)
    path=FINAL/'freeze_manifest.json'
    if path.exists() and json.loads(path.read_text())!=manifest:raise RuntimeError('cannot replace a different final freeze')
    path.write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


def run_final():
    manifest=json.loads((FINAL/'freeze_manifest.json').read_text())
    for path,expected in manifest['hashes'].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:raise RuntimeError('frozen input changed: '+path)
    _,frames=raw_frames();_,af=raw_frames('abnormal')
    models=load_models(OUT/'models.json',frames)
    ml,vl=load_cases('locked');ml=normalize_metadata(ml);ml['role']='locked'
    locked=[];retro=[];traces=[]
    # Locked parents' normal scores are never used in the locked threshold fit.
    for (mode,seed),fits in models.items():
        bg={n:f[f.burst.between(352,411)].copy() for n,f in frames.items()}
        normal_budget=score_raw(fits,bg)
        gen=score_generated(fits,ml,vl)
        locked_frames={n:f[f.burst.between(412,471)].copy() for n,f in frames.items()}
        locked_normal=score_raw(fits,locked_frames);locked_normal['role']='locked'
        allowed={n:f[f.burst.between(352,598)].copy() for n,f in frames.items()}
        raw=score_raw(fits,allowed);abnormal=score_raw(fits,af)
        report=raw[raw.burst.between(472,598)].copy();report['role']='retrospective'
        abnormal['role']='retrospective'
        val=raw[raw.burst.between(352,471)]
        for nominal,b in [(1,0),(6,3)]:
            ft=fit_policy_amended(normal_budget,b,NS);thr=ft['thresholds']
            locked.append(long_predictions(locked_normal,thr,mode,seed,nominal,'normal352_411_only',config_hash()))
            locked.append(long_predictions(gen,thr,mode,seed,nominal,'normal352_411_only',config_hash()))
            traces.append(dict(scope='locked_synthetic',detector=mode,seed=seed,budget=nominal,actual_cap=b,
                denominator=60,achieved=ft['val_alarms'],**threshold_trace(ft),**{f'thr_n{n}':thr[n] for n in NS}))
        for nominal in (1,6):
            ft=fit_policy_amended(val,nominal,NS);thr=ft['thresholds']
            for rr in (report,abnormal):retro.append(long_predictions(rr,thr,mode,seed,nominal,'original_normal352_471',config_hash()))
            traces.append(dict(scope='retrospective_real',detector=mode,seed=seed,budget=nominal,actual_cap=nominal,
                denominator=120,achieved=ft['val_alarms'],**threshold_trace(ft),**{f'thr_n{n}':thr[n] for n in NS}))
    for name,items in [('locked',locked),('retrospective',retro)]:
        out=FINAL/name;out.mkdir(parents=True,exist_ok=True);pred=pd.concat(items,ignore_index=True)
        if pred.duplicated(['detector','case_id','prefix','budget','policy']).any():
            raise AssertionError('duplicate final prediction identity')
        save_csv_gz(pred,out/'predictions.csv.gz');grouped_results(pred).to_csv(out/'results.csv',index=False,float_format='%.12g')
        paired(out,name)
    pd.DataFrame(traces).to_csv(FINAL/'thresholds.csv',index=False,float_format='%.12g')
    p=pd.concat(retro,ignore_index=True);rows=[]
    for (detector,seed,n,budget),g in p.groupby(['detector','seed','prefix','budget']):
        positive=g.label.eq(1);negative=~positive
        tp=int(g.loc[positive,'alarm'].sum());fp=int(g.loc[negative,'alarm'].sum());fn=int(positive.sum())-tp;tn=int(negative.sum())-fp
        rows.append(dict(detector=detector,seed=seed,prefix=n,budget=budget,TP=tp,FP=fp,FN=fn,TN=tn,
            F1=2*tp/(2*tp+fp+fn) if tp else 0.,abstentions=int(g.abstain.sum()),status='retrospective_one_abnormal_recording'))
    pd.DataFrame(rows).to_csv(FINAL/'retrospective_metrics.csv',index=False,float_format='%.12g')
    return pd.DataFrame(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['correction','controls','close','freeze','final'])
    p.add_argument('--control',choices=['forward','reverse'],help='Run one registered control for an independent checkpoint; default runs both.')
    a=p.parse_args()
    if a.control is not None and a.phase!='controls':p.error('--control applies only to controls')
    if a.phase=='correction':run_correction()
    elif a.phase=='controls':run_controls(a.control)
    elif a.phase=='close':print(json.dumps(close_development(),indent=2))
    elif a.phase=='freeze':print(json.dumps(freeze_final(),indent=2))
    else:print(run_final().query('prefix==4').to_string(index=False))

if __name__=='__main__':main()
