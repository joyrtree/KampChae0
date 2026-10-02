"""Fresh-copy, same-installed-environment Run-All for fixed EXP013/015/016.

Scientific bytes must match; explicit clock/local-HEAD exclusions precede run.
This does not claim a fresh conda installation or a new real-failure test set.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from kamp.data_audit import ROOT

AUDIT=ROOT/'results/g5/reproduction'
ROOTS=('results/g4/exp013','results/g4/sequential_v3','results/g5/final_v3','data/generated/prefix_v1')


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_freeze():
    m=json.loads((ROOT/'results/g5/final_v3/freeze_manifest.json').read_text())
    for path,sha in m['hashes'].items():
        if digest(ROOT/path)!=sha:raise RuntimeError('frozen input changed: '+path)
    return m


def worker():
    from kamp.g4_baseline_check import main as baseline
    from kamp.synth.prefix_scenarios import build,audit,OUTPUT_DIR
    from kamp.g4_g5_run import run_correction,run_controls,close_development,freeze_final,run_final,OUT,acceptance
    from kamp.normal_loss_readout import run as loss_run,summarize
    from kamp.g4_g5_report import generate,normal_alarm_fixes
    from kamp.g4_prefix_diagnostics import development
    import pandas as pd
    print('FRESH COPY: BASELINE',flush=True);baseline()
    print('FRESH COPY: GENERATOR',flush=True)
    build(OUTPUT_DIR,review_reference='research/reviews/G4_P_v1_design_review.md');audit(OUTPUT_DIR)
    print('FRESH COPY: PRIMARY TRAINING',flush=True);run_correction()
    t,_=acceptance(pd.read_csv(OUT/'results.csv'));t.to_csv(OUT/'primary_acceptance_checks.csv',index=False,float_format='%.12g')
    primary_loss=summarize(OUT,'primary')
    for filename in ('primary_normal_loss_checkpoint.csv','normal_loss_primary.csv'):
        primary_loss.to_csv(OUT/filename,index=False,float_format='%.12g')
    for scope in ('forward','reverse'):
        print('FRESH COPY: '+scope,flush=True);run_controls(scope)
        p=OUT/'controls'/scope
        summarize(p,scope).to_csv(p/'normal_loss_checkpoint.csv',index=False,float_format='%.12g')
    print('FRESH COPY: DEVELOPMENT CLOSE',flush=True);close_development();loss_run();development();normal_alarm_fixes()
    print('FRESH COPY: FIXED FINAL READ',flush=True);freeze_final();run_final();generate()
    print('FRESH COPY CLOSED',flush=True)


def compare(expected,regen,fresh):
    rel=str(expected.relative_to(ROOT));kind='byte-identical SHA256'
    if not regen.exists():return False,kind
    if expected.name=='runtime.json':return True,'existence only: recorded wall clock'
    if rel=='results/g4/exp013/summary.json':
        a=json.loads(expected.read_text());b=json.loads(regen.read_text())
        for field in ('wall_seconds','utc','repository_head'):a.pop(field);b.pop(field)
        return a==b,'all JSON fields except predeclared wall_seconds/utc/local HEAD'
    if rel=='results/g4/exp013/provenance.json':
        a=json.loads(expected.read_text());b=json.loads(regen.read_text());valid=True
        for base,obj in ((ROOT,a),(fresh,b)):
            valid=valid and all(digest(base/r)==sha for r,sha in obj['output_sha256'].items())
            for r in ('results/g4/exp013/summary.json','research/experiments/EXP-013/README.md'):obj['output_sha256'].pop(r)
        return valid and a==b,'self-consistent provenance except hashes of predeclared clock/HEAD notes'
    return digest(expected)==digest(regen),kind


def run_fresh():
    from kamp.artifact_storage import restore_all
    restored=restore_all(ROOT/'results')
    verify_freeze()
    import numpy,pandas,scipy,sklearn,torch,matplotlib
    from kamp.paper_code import prepare_sources
    sources=prepare_sources();AUDIT.mkdir(parents=True,exist_ok=True);start=time.time();rows=[]
    with tempfile.TemporaryDirectory(prefix='kamp-g4-g5-reproduction-') as temp:
        fresh=Path(temp)/'KampChae0'
        shutil.copytree(ROOT,fresh,ignore=shutil.ignore_patterns('.git','__pycache__','.ipynb_checkpoints'))
        for rel in ('results/g4','results/g5','data/generated/prefix_v1'):shutil.rmtree(fresh/rel,ignore_errors=True)
        subprocess.run(['git','init','--quiet'],cwd=fresh,check=True)
        subprocess.run(['git','add','src','configs','notebooks'],cwd=fresh,check=True)
        subprocess.run(['git','-c','user.name=KAMP reproduction','-c','user.email=reproduction@local','commit','--quiet','-m','Local reproduction snapshot'],cwd=fresh,check=True)
        env=os.environ.copy()
        dependency_paths=[p for p in env.get('PYTHONPATH','').split(os.pathsep)
                          if p and Path(p).resolve()!=ROOT/'src']
        env['PYTHONPATH']=os.pathsep.join([str(fresh/'src')]+dependency_paths)
        env['MPLCONFIGDIR']=str(Path(temp)/'mpl')
        with (AUDIT/'stdout.txt').open('w') as log:
            result=subprocess.run([sys.executable,'-m','kamp.g4_g5_reproduce','--worker'],cwd=fresh,env=env,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError('fresh-copy worker failed; see results/g5/reproduction/stdout.txt')
        for root in ROOTS:
            for e in sorted((ROOT/root).rglob('*')):
                if not e.is_file():continue
                if any(p.endswith('.parts') for p in e.relative_to(ROOT).parts):continue
                r=fresh/e.relative_to(ROOT);passed,kind=compare(e,r,fresh)
                rows.append(dict(path=str(e.relative_to(ROOT)),expected_sha256=digest(e),regenerated_sha256=digest(r) if r.exists() else None,comparison=kind,passed=passed))
        report={'passed':all(r['passed'] for r in rows),'files_compared':len(rows),
            'byte_identity_required':sum(r['comparison']=='byte-identical SHA256' for r in rows),
            'elapsed_seconds':time.time()-start,'fresh_source_copy':True,'fresh_environment':False,
            'scope':'EXP013, raw-parent generator, EXP015 primary/controls, EXP016 fixed final; no tuning',
            'upstream_cache':'verified pinned originals reused',
            'storage_parts_verified':True,'large_reference_files_restored':restored,
            'versions':{'python':platform.python_version(),'numpy':numpy.__version__,'pandas':pandas.__version__,
                'scipy':scipy.__version__,'sklearn':sklearn.__version__,'torch':torch.__version__,'matplotlib':matplotlib.__version__},
            'source_checks':sources,'files':rows}
        (AUDIT/'audit.json').write_text(json.dumps(report,indent=2)+'\n');pandas.DataFrame(rows).to_csv(AUDIT/'comparison.csv',index=False)
    verify_freeze()
    if not report['passed']:raise RuntimeError('fresh-copy reproduction mismatch; see comparison.csv')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker',action='store_true');a=p.parse_args()
    worker() if a.worker else print(json.dumps(run_fresh(),indent=2))
