"""Build the supplementary-experiment package (보충 실험 패키지) from this repository.

The main submission ZIP reproduces PACE and every table it prints. The report also cites
experiments that live outside that ZIP: the synthetic-anomaly networks (table 2-6, 3-3), the
improvement candidates (table 2-7a), the operating-point audit, the time-axis check (1.2), the
recheck replay (4.2) and others. This script copies exactly the code that produced them into a
second, self-contained package with judge-readable names, the same way build_submission.py
built the main package:

* module, folder and output names are rewritten by the fixed text maps below (no science logic
  is edited); shared PACE modules are copied exactly as in the main package;
* pre-registration cards are copied byte for byte (three experiments check their SHA-256);
* the six main-package tables that two experiments read are copied as inputs;
* two orchestration edits, both listed in EDITS: the synthetic-network read no longer
  re-verifies against the original G4/G5 reference files (100 MB, not shipped; that check
  passed in the development repository and its record is shipped), and two research scripts
  write to outputs/ instead of their old folders.

    python g6/5_작업도구/build_supplement.py <empty target dir>/KAMP_PACE_supplementary

The target is then executed (two notebooks, two environments) and compared with the repository
results by g6/5_작업도구/verify_supplement.py.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import nbformat

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_submission import MODULES as MAIN_MODULES  # noqa: E402
from build_submission import REPO, ROLES as MAIN_ROLES  # noqa: E402
from build_submission import rewrite as main_rewrite  # noqa: E402

TEMPLATES = Path(__file__).resolve().parent / "supplement_templates"

#: shared PACE modules, copied exactly as in the main package
SHARED = ["data_audit", "features", "exp001_pipeline", "exp003_r2_table", "exp003b_r2_table_revised",
          "exp004_failure_readout", "exp010_robustness", "threshold_order_audit", "notebook_utils"]

#: supplementary code: repository source -> package path under src/kamp, Korean role line
CODE = [
    ("src/kamp/data_relations.py", "data_relations.py",
     "1.1·1.5절: 채널 관계 진단(0.6 Hz 주기 성분, 전류-진동 관계, 진동 채널 상관)"),
    ("src/kamp/time_axis_check.py", "time_axis_check.py",
     "1.2절·표 1-3: 시간축 점검(샘플 간격, 사이클 누락·끊김, 1버스트=1사이클 비율, 불규칙 버스트의 점수·경보)"),
    ("research/g4/g4_discriminating_checks.py", "channel_union_ensemble.py",
     "표 2-7a 앙상블: 채널별 합집합 경보와 PACE 비교(DX-0~3)"),
    ("research/g4/iter/g4_iter_eval.py", "candidate_common_read.py",
     "표 2-7a 개선 후보 공통 판독: PACE와 같은 분할·임계값·같은 날 운전변화로 후보를 읽는 함수"),
    ("research/g4/iter/g4_premise_checks.py", "candidate_premise_checks.py",
     "표 2-7a 부하·운전모드 보정, 특징 보강 5종의 전제 점검"),
    ("research/g4/iter/g4_full_reads.py", "candidate_full_reads.py",
     "표 2-7a 특징 보강(전류 형상, 단일 샘플 영향 제거)의 전체 판독"),
    ("src/kamp/synth/__init__.py", "scenarios/__init__.py", None),
    ("src/kamp/synth/prefix_scenarios.py", "scenarios/prefix_scenarios.py",
     "주입 변화 시나리오(전류·진동 수준 이동 등) 생성기: 정상 사이클에 변화를 넣어 합성 사례를 만든다"),
    ("src/kamp/exp017_p3.py", "covariance_shrinkage.py",
     "표 2-7a 공분산 축소 추정(Ledoit-Wolf) vs PACE, 4.7절 학습 구간 진단"),
    ("src/kamp/exp018_p4_audit.py", "operating_point_audit.py",
     "2.8절 운영점 전수 확인(임계값 조합 약 150만 개), 표 4-2 같은 날 경보, 3.6절 임계값 대비 점수, 6.3절 독립 재계산"),
    ("src/kamp/exp020_btrack.py", "adaptive_center_tracking.py",
     "표 2-7a 적응형 기준(정상 중심 실시간 추적) vs PACE, 3.3절 평균 이동 비중"),
    ("results/exp020/recompute_verdict.py", "adaptive_center_tracking_verdict_check.py",
     "적응형 기준 실험의 판정을 저장된 결과만으로 독립 재계산"),
    ("src/kamp/exp021_bseq.py", "sequential_score_accumulation.py",
     "표 2-7a 시점 결합(시점별 점수 누적) vs PACE, 그림 4-1 오경보 예산 곡선, 4.2절 주입 변화 탐지"),
    ("results/exp021/recompute_verdict.py", "sequential_score_accumulation_verdict_check.py",
     "시점 결합 실험의 판정을 저장된 결과만으로 독립 재계산"),
    ("src/kamp/alarm_recheck_replay.py", "alarm_recheck_replay.py",
     "4.2절: 재검사(다음 사이클 확인) 규칙의 재생 계산, 주의 전용 경보, 시간당 경보 부하"),
    ("src/kamp/report_numbers_supplementary.py", "report_numbers_supplementary.py",
     "보고서 수치 대조표: 보충 실험에 근거한 보고서 수치를 결과 파일에서 다시 읽어 일치 여부를 기록"),
    ("src/kamp/g4r/__init__.py", "synthetic_nn_train/__init__.py", None),
    ("src/kamp/g4r/common.py", "synthetic_nn_train/common.py",
     "2.7절 합성 이상 학습 신경망: 공통 설정·특징·모델 형식"),
    ("src/kamp/g4r/baseline.py", "synthetic_nn_train/baseline.py",
     "2.7절 합성 학습 전 PACE 점수 재현 확인(브리지)"),
    ("src/kamp/g4r/scenarios.py", "synthetic_nn_train/scenarios.py",
     "2.7절 합성 이상(주입 변화) 데이터 생성"),
    ("src/kamp/g4r/source_nets.py", "synthetic_nn_train/source_nets.py",
     "2.7절 단계 0~②: 합성 기본 신경망, 관측 가시성, 실패학습(LfF) 신경망"),
    ("src/kamp/g4r/heads.py", "synthetic_nn_train/heads.py",
     "2.7절 단계 ②~⑤: 출력층 재학습, 정상-합성 혼합(CAPMix), 난이도·영향(IMPACT) 가중, 실제 정상 추가"),
    ("src/kamp/g4r/pipeline.py", "synthetic_nn_train/pipeline.py",
     "2.7절 합성 학습 전체 실행: 학습 → 개발 판정 → 구성 고정"),
    ("src/kamp/g5r/__init__.py", "synthetic_nn_read/__init__.py", None),
    ("src/kamp/g5r/read.py", "synthetic_nn_read/read.py",
     "표 2-6·3-3: 고정된 신경망 10구성과 PACE를 실제 이상 기록·잠금 합성 자료에서 한 번 판독"),
    ("src/kamp/g5r/analysis.py", "synthetic_nn_read/analysis.py",
     "표 2-6·3-3, 3.6절: AUROC, 시드 범위, 조건별 미탐·오경보(사이클 길이 등) 집계"),
    ("src/kamp/g5r/audit.py", "synthetic_nn_read/audit.py",
     "합성 학습 판독 결과의 독립 재계산"),
    ("src/kamp/g5r/pipeline.py", "synthetic_nn_read/pipeline.py",
     "표 2-6·3-3 전체 실행: 판독 → 추가 집계 → 독립 재계산 → 요약"),
]

#: replacements for one source file only, applied first (old, new)
EDITS: dict[str, list[tuple[str, str]]] = {
    "src/kamp/data_relations.py": [
        ("Writes results/g1/11_relations.csv.", "Writes outputs/sec1_channel_relations/channel_relations.csv."),
        ("from kamp.data_audit import (OUT, PROC,", "from kamp.data_audit import (ROOT, PROC,"),
        ('    out.to_csv(OUT / "11_relations.csv", index=False)',
         '    (ROOT / "outputs" / "sec1_channel_relations").mkdir(parents=True, exist_ok=True)\n'
         '    out.to_csv(ROOT / "outputs" / "sec1_channel_relations" / "channel_relations.csv", index=False)'),
    ],
    "research/g4/g4_discriminating_checks.py": [
        ('OUT = Path(__file__).resolve().parent / "out"',
         'OUT = Path(__file__).resolve().parents[2] / "outputs" / "sec2_channel_union_ensemble"'),
        ("PYTHONPATH=src python research/g4/g4_discriminating_checks.py   (writes research/g4/out/)",
         "PYTHONPATH=src python -m kamp.channel_union_ensemble   (writes outputs/sec2_channel_union_ensemble/)"),
    ],
    "research/g4/iter/g4_premise_checks.py": [
        ('OUT = Path(__file__).resolve().parent / "out"',
         'OUT = Path(__file__).resolve().parents[2] / "outputs" / "sec2_load_mode_feature_variants"'),
        ("PYTHONPATH=src python research/g4/iter/g4_premise_checks.py  -> research/g4/iter/out/premise_*.csv",
         "PYTHONPATH=src python -m kamp.candidate_premise_checks  -> outputs/sec2_load_mode_feature_variants/premise_*.csv"),
    ],
    "research/g4/iter/g4_full_reads.py": [
        ('OUT = Path(__file__).resolve().parent / "out"',
         'OUT = Path(__file__).resolve().parents[2] / "outputs" / "sec2_load_mode_feature_variants"'),
        ("PYTHONPATH=src:research/g4/iter python research/g4/iter/g4_full_reads.py -> research/g4/iter/out/full_*.csv",
         "PYTHONPATH=src python -m kamp.candidate_full_reads -> outputs/sec2_load_mode_feature_variants/full_*.csv"),
    ],
    # the original G4/G5 reference files are not shipped; the repository record of that check is
    "src/kamp/g5r/pipeline.py": [
        ("from kamp.g5r import analysis, audit, read, verify", "from kamp.g5r import analysis, audit, read"),
        ('    verified = verify.run()\n',
         '    verified = json.loads((ROOT / "records" / "synthetic_nn_reference_check.json").read_text())\n'
         '    verified["status"] += " (development-repository record; reference files not shipped)"\n'),
        ("from kamp.g4r.common import raw_frames, write_json",
         "from kamp.data_audit import ROOT\nfrom kamp.g4r.common import raw_frames, write_json"),
    ],
}

#: supplement-wide text map, applied after EDITS and before the main package map
SUPP_MAP: list[tuple[str, str]] = [
    # module names
    ('"research/g4/iter/g4_iter_eval.py"', '"src/kamp/candidate_common_read.py"'),
    ("research/g4/iter/g4_iter_eval.py", "src/kamp/candidate_common_read.py"),
    ("import g4_iter_eval as ev", "import kamp.candidate_common_read as ev"),
    ("g4_iter_eval", "candidate_common_read"),
    ("kamp.exp017_p3", "kamp.covariance_shrinkage"), ("exp017_p3", "covariance_shrinkage"),
    ("kamp.exp018_p4_audit", "kamp.operating_point_audit"), ("exp018_p4_audit", "operating_point_audit"),
    ("kamp.exp020_btrack", "kamp.adaptive_center_tracking"), ("exp020_btrack", "adaptive_center_tracking"),
    ("kamp.exp021_bseq", "kamp.sequential_score_accumulation"), ("exp021_bseq", "sequential_score_accumulation"),
    ("kamp.synth.prefix_scenarios", "kamp.scenarios.prefix_scenarios"), ("kamp.synth", "kamp.scenarios"),
    ("src/kamp/g4r", "src/kamp/synthetic_nn_train"), ("kamp.g4r", "kamp.synthetic_nn_train"),
    ("src/kamp/g5r", "src/kamp/synthetic_nn_read"), ("kamp.g5r", "kamp.synthetic_nn_read"),
    # pre-registration cards and frozen inputs (copied byte for byte)
    ("research/experiments/EXP-017/card.md", "preregistration/covariance_shrinkage_card.md"),
    ("research/experiments/EXP-018/card.sha256", "preregistration/operating_point_audit_card.sha256"),
    ("research/experiments/EXP-018/card.md", "preregistration/operating_point_audit_card.md"),
    ("research/experiments/EXP-020/card.sha256", "preregistration/adaptive_center_tracking_card.sha256"),
    ("research/experiments/EXP-020/card.md", "preregistration/adaptive_center_tracking_card.md"),
    ("research/experiments/EXP-021/card.sha256", "preregistration/sequential_score_accumulation_card.sha256"),
    ("research/experiments/EXP-021/card.md", "preregistration/sequential_score_accumulation_card.md"),
    ('ROOT / "research" / "g4" / "scenarios" / "SC-P_v1.md"', 'ROOT / "preregistration" / "injected_change_scenarios_card.md"'),
    ('ROOT / "research" / "g4" / "EXECUTION_SCOPE_2026-10-01.md"', 'ROOT / "preregistration" / "synthetic_execution_scope.md"'),
    ("research/g4/scenarios/SC-P_v1.md", "preregistration/injected_change_scenarios_card.md"),
    ("research/g4/EXECUTION_SCOPE_2026-10-01.md", "preregistration/synthetic_execution_scope.md"),
    ("research/checkpoints/2026-10-02_controls_observation_partial.json",
     "preregistration/synthetic_nn_controls_observation_before_rerun.json"),
    ("research/g4/ITERATIONS.md", "preregistration/candidate_variants_rules.md"),
    ("configs/prefix_sequential_v2.json", "configs/synthetic_nn_protocol.json"),
    ('ROOT / "configs" / "prefix_sequential_v2.json"', 'ROOT / "configs" / "synthetic_nn_protocol.json"'),
    # inputs taken from the main package outputs
    ('G3 = ROOT / "results/g3"', 'G3 = ROOT / "inputs/main_package_tables"'),
    ('ROOT / "results" / "g3" / "exp004_scores.csv"', 'ROOT / "inputs" / "main_package_tables" / "pace_scores.csv"'),
    ("results/g3/", "inputs/main_package_tables/"),
    # output folders
    ('"results" / "exp018" / "run1"', '"outputs" / "sec2_operating_point_audit" / "run1"'),
    ('"results" / "exp017"', '"outputs" / "sec2_covariance_shrinkage"'),
    ("results/exp017", "outputs/sec2_covariance_shrinkage"),
    ("results/exp018", "outputs/sec2_operating_point_audit"),
    ("results/exp020", "outputs/sec2_adaptive_center_tracking"),
    ("results/exp021", "outputs/sec2_sequential_score_accumulation"),
    ('"results" / "g4r"', '"outputs" / "sec2_synthetic_nn_train"'), ("results/g4r", "outputs/sec2_synthetic_nn_train"),
    ('"results" / "g5r"', '"outputs" / "sec2_synthetic_nn_read"'), ("results/g5r", "outputs/sec2_synthetic_nn_read"),
    ('"data" / "generated" / "g4r_prefix_v1"', '"data" / "generated" / "synthetic_prefixes"'),
    ("data/generated/g4r_prefix_v1", "data/generated/synthetic_prefixes"),
    ('"results" / "time_axis_check"', '"outputs" / "sec1_time_axis_check"'),
    ('"results" / "alarm_recheck_replay"', '"outputs" / "sec4_alarm_recheck_replay"'),
    ("results/g1/11_relations.csv", "outputs/sec1_channel_relations/channel_relations.csv"),
    ('BASE = OUT / "exp013"', 'BASE = OUT / "pace_score_bridge"'),
    ('G4R_OUT / "exp013"', 'G4R_OUT / "pace_score_bridge"'),
    ('"results" / "report_numbers_supplementary.csv"', '"outputs" / "report_numbers_supplementary.csv"'),
    ("results/time_axis_check/", "outputs/sec1_time_axis_check/"),
    ("results/alarm_recheck_replay/", "outputs/sec4_alarm_recheck_replay/"),
    ("results/g4/prefix_v1/", "records/synthetic_nn_first_study/"),
    ("research/g4/iter/out/", "outputs/sec2_load_mode_feature_variants/"),
    ("research/g4/out/", "outputs/sec2_channel_union_ensemble/"),
]

#: main-package tables read by the supplementary code (repository name)
MAIN_TABLES = ["threshold_order_thresholds.csv", "threshold_order_budget_attribution.csv",
               "threshold_order_desc_vs_asc.csv", "exp010_within_day_control.csv",
               "exp003b_r2_comparison_table.csv", "exp004_scores.csv"]

#: byte-for-byte copies: repository path -> package path
VERBATIM = {
    "research/experiments/EXP-017/card.md": "preregistration/covariance_shrinkage_card.md",
    "research/experiments/EXP-018/card.md": "preregistration/operating_point_audit_card.md",
    "research/experiments/EXP-018/card.sha256": "preregistration/operating_point_audit_card.sha256",
    "research/experiments/EXP-020/card.md": "preregistration/adaptive_center_tracking_card.md",
    "research/experiments/EXP-020/card.sha256": "preregistration/adaptive_center_tracking_card.sha256",
    "research/experiments/EXP-021/card.md": "preregistration/sequential_score_accumulation_card.md",
    "research/experiments/EXP-021/card.sha256": "preregistration/sequential_score_accumulation_card.sha256",
    "research/experiments/EXP-015/card.md": "preregistration/synthetic_nn_train_card.md",
    "research/experiments/EXP-016/card.md": "preregistration/synthetic_nn_read_card.md",
    "research/g4/scenarios/SC-P_v1.md": "preregistration/injected_change_scenarios_card.md",
    "research/g4/EXECUTION_SCOPE_2026-10-01.md": "preregistration/synthetic_execution_scope.md",
    "research/g4/ITERATIONS.md": "preregistration/candidate_variants_rules.md",
    "research/checkpoints/2026-10-02_controls_observation_partial.json":
        "preregistration/synthetic_nn_controls_observation_before_rerun.json",
    "configs/prefix_sequential_v2.json": "configs/synthetic_nn_protocol.json",
    "configs/paper_sources.json": "configs/paper_sources.json",
    # development-repository records that are not re-run here
    "results/g5r/verification/summary.json": "records/synthetic_nn_reference_check.json",
    "results/g4r/verification/summary.json": "records/synthetic_nn_train_reference_check.json",
    "research/g4/G4_DX_results.md": "records/channel_union_ensemble_report.md",
    "research/experiments/EXP-018/report.md": "records/operating_point_audit_report.md",
    "research/experiments/EXP-020/report.md": "records/adaptive_center_tracking_report.md",
    "research/experiments/EXP-021/report.md": "records/sequential_score_accumulation_report.md",
    "results/g4/prefix_v1/training_history.csv": "records/synthetic_nn_first_study/training_history.csv",
    "results/g4/prefix_v1/results.csv": "records/synthetic_nn_first_study/results.csv",
    "results/g4/prefix_v1/runtime.json": "records/synthetic_nn_first_study/runtime.json",
}


def rewrite(text: str, source: str | None = None) -> str:
    for a, b in EDITS.get(source, []):
        if a not in text:
            raise AssertionError(f"{source}: edit anchor not found: {a[:60]!r}")
        text = text.replace(a, b)
    for a, b in SUPP_MAP:
        text = text.replace(a, b)
    return main_rewrite(text)


def build(target: Path) -> None:
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"{target} is not empty")
    kamp = target / "src" / "kamp"
    kamp.mkdir(parents=True)
    (kamp / "__init__.py").write_text(
        '"""KAMP 2026 과제 ③ — PACE 보충 실험 패키지 (보고서 2·3·4장의 비교 실험)."""\n', encoding="utf-8")
    for old in SHARED:
        new = MAIN_MODULES[old]
        src = (REPO / "src" / "kamp" / f"{old}.py").read_text(encoding="utf-8")
        header = f"# 역할: {MAIN_ROLES[new]} (메인 제출 패키지와 같은 파일)\n"
        (kamp / f"{new}.py").write_text(header + main_rewrite(src), encoding="utf-8")
    for old, new, role in CODE:
        src = (REPO / old).read_text(encoding="utf-8")
        p = kamp / new
        p.parent.mkdir(parents=True, exist_ok=True)
        header = f"# 역할: {role}\n" if role else ""
        p.write_text(header + rewrite(src, old), encoding="utf-8")
    for name in ("press_data_normal.csv", "outlier_data.csv"):
        (target / "data" / "raw").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / "data" / "raw" / name, target / "data" / "raw" / name)
    (target / "data" / "processed").mkdir(parents=True)
    shutil.copyfile(REPO / "data" / "processed" / "split_manifest_v1.csv",
                    target / "data" / "processed" / "burst_split_manifest.csv")
    tables = target / "inputs" / "main_package_tables"
    tables.mkdir(parents=True)
    for name in MAIN_TABLES:
        text = (REPO / "results" / "g3" / name).read_text(encoding="utf-8")
        (tables / main_rewrite(name)).write_text(main_rewrite(text), encoding="utf-8")
    for old, new in VERBATIM.items():
        (target / new).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / old, target / new)
    for name in ("README.md", "requirements.txt", "requirements_synthetic_nn.txt",
                 "environment.yml", "environment_synthetic_nn.yml"):
        shutil.copyfile(TEMPLATES / name, target / name)
    for name, nb in notebooks().items():
        nbformat.write(nb, target / name)


def md(s: str):
    return nbformat.v4.new_markdown_cell(s.strip("\n"))


def code(s: str):
    return nbformat.v4.new_code_cell(s.strip("\n"))


SETUP = """
import hashlib, pathlib, platform, sys
ROOT = pathlib.Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from IPython.display import display
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 80)
print("python", platform.python_version(), "| numpy", np.__version__, "| pandas", pd.__version__)
EXPECTED = {
    "press_data_normal.csv": "f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7",
    "outlier_data.csv": "9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e",
}
for name, want in EXPECTED.items():
    got = hashlib.sha256((ROOT / "data" / "raw" / name).read_bytes()).hexdigest()
    print(f"{name:24s} SHA-256 {'일치' if got == want else '불일치'}")
    assert got == want, f"{name}: 원자료가 제출 시점 파일과 다릅니다"
from kamp.notebook_utils import run_step
"""


def notebooks() -> dict[str, nbformat.NotebookNode]:
    part1 = [
        md("""
# KAMP 2026 과제 ③ — PACE 보충 실험 ① 비교 실험·추가 검증

보고서에서 메인 제출 노트북(`RUN_ALL.ipynb`) 밖에 있던 실험을 원자료부터 다시 실행합니다.
환경은 메인 패키지와 같습니다(`environment.yml`). **약 2분, CPU만 사용.**

| 단계 | 보고서 위치 | 내용 | 결과 폴더 |
|---|---|---|---|
| 1 | — | 실행 환경, 원자료 SHA-256 확인 | 화면 |
| 2 | 1.1·1.5절 | 채널 관계 진단(0.6 Hz 주기 성분, 전류-진동 관계) | `outputs/sec1_channel_relations/` |
| 3 | 표 2-7a 앙상블 | 채널별 합집합 경보 vs PACE | `outputs/sec2_channel_union_ensemble/` |
| 4 | 표 2-7a 부하·모드·특징 | 개선 후보 5종의 전제 점검과 전체 판독 | `outputs/sec2_load_mode_feature_variants/` |
| 5 | 표 2-7a 공분산, 4.7절 | 공분산 축소 추정(Ledoit-Wolf) vs PACE, 학습 구간 진단 | `outputs/sec2_covariance_shrinkage/` |
| 6 | 2.8절, 표 4-2, 3.6절, 6.3절 | 운영점 전수 확인, 같은 날 경보, 임계값 대비 점수, 독립 재계산 | `outputs/sec2_operating_point_audit/` |
| 7 | 표 2-7a 적응형 기준, 3.3절 | 정상 중심 실시간 추적 vs PACE | `outputs/sec2_adaptive_center_tracking/` |
| 8 | 표 2-7a 시점 결합, 그림 4-1 | 시점별 점수 누적 vs PACE, 오경보 예산 곡선 | `outputs/sec2_sequential_score_accumulation/` |
| 9 | 1.2절, 표 1-3 | 시간축 점검 | `outputs/sec1_time_axis_check/` |
| 10 | 4.2절 | 재검사 규칙 재생 계산, 시간당 경보 부하 | `outputs/sec4_alarm_recheck_replay/` |
| 11 | 1~6장 | 보고서 수치 대조표 | `outputs/report_numbers_supplementary.csv` |

모델(PACE)·임계값·특징은 메인 패키지와 같은 코드입니다. 표 2-6·3-3의 합성 이상 학습 신경망은
PyTorch가 필요해 `RUN_PART2_synthetic_nn.ipynb`로 나눴습니다.
"""),
        md("## 1. 실행 환경과 원자료 확인"),
        code(SETUP),
        md("""
## 2. 채널 관계 진단 (1.1·1.5절)
전류의 0.6 Hz 주기 성분이 대역 전력에서 차지하는 비율, 전류-진동 크기 관계, 두 진동 채널의 상관(정상 vs 이상)을 계산합니다.
"""),
        code("""
import kamp.data_relations as data_relations
run_step("sup02_channel_relations", data_relations.main)
display(pd.read_csv(ROOT / "outputs/sec1_channel_relations/channel_relations.csv"))
"""),
        md("""
## 3. 채널별 합집합 앙상블 (표 2-7a 첫 줄)
세 채널을 따로 본 경보를 합친 앙상블이 PACE보다 일찍 경보하는지, 같은 날 운전변화 경보는 어떻게 되는지 봅니다.
"""),
        code("""
import kamp.channel_union_ensemble as channel_union_ensemble
run_step("sup03_channel_union_ensemble", channel_union_ensemble.main)
display(pd.read_csv(ROOT / "outputs/sec2_channel_union_ensemble/dx1_within_day_forward.csv"))
"""),
        md("""
## 4. 부하·운전모드 보정과 특징 보강 5종 (표 2-7a)
미리 정한 판독 규칙(`preregistration/candidate_variants_rules.md`)으로 전제를 먼저 점검하고, 전제가 성립한 2종만 전체 판독합니다.
"""),
        code("""
import kamp.candidate_premise_checks as candidate_premise_checks
import kamp.candidate_full_reads as candidate_full_reads
run_step("sup04a_candidate_premise_checks", candidate_premise_checks.main)
run_step("sup04b_candidate_full_reads", candidate_full_reads.main)
display(pd.read_csv(ROOT / "outputs/sec2_load_mode_feature_variants/premise_summary.csv"))
display(pd.read_csv(ROOT / "outputs/sec2_load_mode_feature_variants/full_verdicts.csv"))
"""),
        md("""
## 5. 공분산 축소 추정 (표 2-7a 공분산, 4.7절 학습 구간)
PACE의 공분산을 Ledoit-Wolf 축소 추정으로 바꾼 후보와, 학습 정상 구간을 줄이거나 솎았을 때의 탐지를 봅니다.
"""),
        code("""
import json
import kamp.covariance_shrinkage as covariance_shrinkage
run_step("sup05_covariance_shrinkage", covariance_shrinkage.main)
d = ROOT / "outputs/sec2_covariance_shrinkage"
display(pd.read_csv(d / "real_frozen_protocol_compare.csv"))
display(pd.read_csv(d / "within_day_normal_fp.csv"))
display(pd.read_csv(d / "diagnostic_training_amount.csv"))
"""),
        md("""
## 6. 운영점 전수 확인과 독립 재계산 (2.8절, 표 4-2, 3.6절, 6.3절)
검증 정상에서 임계값 조합을 전수 확인해 같은 예산에서 더 낮출 수 있는 조합이 없는지 보고,
같은 날 운전변화 경보와 이상 사이클의 임계값 대비 점수를 다시 계산합니다. 마지막으로 프로젝트 코드를 쓰지 않는
별도 구현으로 점수·임계값·탐지·오경보를 다시 계산해 대조합니다.
"""),
        code("""
import kamp.operating_point_audit as operating_point_audit
run_dir = ROOT / "outputs/sec2_operating_point_audit/run1"
run_step("sup06a_operating_point_audit", operating_point_audit.run, run_dir)
run_step("sup06b_independent_recomputation", operating_point_audit.independent, run_dir)
print(json.loads((run_dir / "audit_status.json").read_text())["status"])
ind = json.loads((ROOT / "outputs/sec2_operating_point_audit/independent_recomputation.json").read_text())
print("독립 재계산:", ind["n_checks"], "개 항목, 모두 통과" if ind["all_checks_pass"] else "불일치 있음")
display(pd.read_csv(run_dir / "A5_dominance.csv"))
display(pd.read_csv(run_dir / "A9_within_day_report.csv")[["direction", "nominal_budget", "report_alarms_over_exposure", "report_alarm_ids"]])
"""),
        md("""
## 7. 적응형 기준 (표 2-7a 적응형 기준, 3.3절)
정상 중심을 실시간으로 천천히 따라가는 후보(보호 장치 포함)를 PACE와 비교하고, 저장된 결과만으로 판정을 독립 재계산합니다.
"""),
        code("""
import subprocess
import kamp.adaptive_center_tracking as adaptive_center_tracking
d = ROOT / "outputs/sec2_adaptive_center_tracking"
run_step("sup07a_adaptive_center_tracking", adaptive_center_tracking.run, d / "run1", False)
check = subprocess.run([sys.executable, "src/kamp/adaptive_center_tracking_verdict_check.py", "outputs/sec2_adaptive_center_tracking/run1"],
                       capture_output=True, text=True, cwd=ROOT)
print("독립 재계산 종료 코드:", check.returncode)
print("판정:", json.loads((d / "run1/verdict.json").read_text())["outcome"])
display(pd.read_csv(d / "run1/normal_false_alarms.csv"))
display(pd.read_csv(d / "run1/mean_shift_EOF.csv"))
"""),
        md("""
## 8. 시점 결합 (표 2-7a 시점 결합, 그림 4-1, 4.2절)
0.1·0.2·0.3초 점수를 누적해 한 번에 판정하는 후보를 PACE와 비교하고, 오경보 예산 c별 정상 경보·주입 변화 탐지 곡선을 만듭니다.
"""),
        code("""
import kamp.sequential_score_accumulation as sequential_score_accumulation
d = ROOT / "outputs/sec2_sequential_score_accumulation"
run_step("sup08a_sequential_score_accumulation", sequential_score_accumulation.run, d / "run1", False)
check = subprocess.run([sys.executable, "src/kamp/sequential_score_accumulation_verdict_check.py", "outputs/sec2_sequential_score_accumulation/run1"],
                       capture_output=True, text=True, cwd=ROOT)
print("독립 재계산 종료 코드:", check.returncode)
print("판정:", json.loads((d / "run1/verdict.json").read_text())["outcome"])
display(pd.read_csv(d / "run1/budget_curve.csv").iloc[:, :12])
"""),
        md("""
## 9. 시간축 점검 (1.2절, 표 1-3)
버스트 안 샘플 간격, 분할 기준 범위, 시작 간격, 사이클 누락(약 두 주기 간격), 기록 끊김(한 사이클이 두 버스트로 나뉜 곳),
1버스트=1사이클 비율, 그리고 불규칙 버스트의 PACE 점수·경보를 계산합니다.
"""),
        code("""
import kamp.time_axis_check as time_axis_check
run_step("sup09_time_axis_check", time_axis_check.main)
d = ROOT / "outputs/sec1_time_axis_check"
for name in ["sample_spacing_and_gap_rule", "cycle_structure_summary", "short_bursts", "irregular_bursts_scores_and_alarms"]:
    display(pd.read_csv(d / f"{name}.csv"))
"""),
        md("""
## 10. 재검사 규칙 재생 계산 (4.2절)
“다음 사이클에서도 엄격 경보가 나면 확정”하는 규칙을 이미 기록된 경보에 대입합니다(운영 제안의 사후 계산이며, 모델은 바뀌지 않습니다).
"""),
        code("""
import kamp.alarm_recheck_replay as alarm_recheck_replay
run_step("sup10_alarm_recheck_replay", alarm_recheck_replay.main)
d = ROOT / "outputs/sec4_alarm_recheck_replay"
for name in ["within_day_consecutive_alarms", "abnormal_confirmation_delay", "alarm_load_per_hour"]:
    display(pd.read_csv(d / f"{name}.csv"))
"""),
        md("""
## 11. 보고서 수치 대조표 (이 노트북 범위)
보충 실험에 근거한 보고서 수치를 결과 파일에서 다시 읽어, 보고서에 적힌 값과 같은지 표로 남깁니다.
합성 이상 학습(표 2-6·3-3) 행은 `RUN_PART2_synthetic_nn.ipynb`를 실행하면 함께 채워집니다.
"""),
        code("""
import kamp.report_numbers_supplementary as report_numbers
run_step("sup11_report_numbers", report_numbers.main)
table = pd.read_csv(ROOT / "outputs/report_numbers_supplementary.csv")
print(f"보고서 수치 {int(table.agrees.sum())}/{len(table)}개 일치")
display(table[["report_location", "item", "reported", "computed", "agrees"]])
"""),
    ]
    part2 = [
        md("""
# KAMP 2026 과제 ③ — PACE 보충 실험 ② 합성 이상 학습 신경망 (표 2-6, 표 3-3)

보고서 2.7절의 합성 이상 학습 신경망 10구성과 PACE를 같은 조건에서 비교합니다. PyTorch가 필요하므로
별도 환경(`environment_synthetic_nn.yml`)에서 실행합니다. **약 30분, CPU만 사용, 시드 3개.**

| 단계 | 내용 | 결과 폴더 |
|---|---|---|
| 1 | 실행 환경, 원자료 확인 | 화면 |
| 2 | PACE 점수 재현 확인 → 정상 사이클에 변화를 주입한 합성 데이터 생성 → 신경망 10구성 학습(3시드) → 미리 정한 기준으로 개발 판정 → 구성 고정 | `outputs/sec2_synthetic_nn_train/` |
| 3 | 고정된 구성을 실제 이상 기록과 잠금 합성 자료에서 한 번만 판독, AUROC·시드 범위·조건별 미탐 집계, 독립 재계산 | `outputs/sec2_synthetic_nn_read/` |
| 4 | 보고서 수치 대조표(1·2부 전체) | `outputs/report_numbers_supplementary.csv` |

신경망 구성 이름(보고서 표 2-6): `SYN-OCE` 합성 기본 신경망 · `SYN-OVCE` +관측 가시성 · `SYN-OLFF` 난이도 재가중 신경망(LfF) ·
`SYN-HOFF` 출력층 재학습 · `SYN-HCAP` +정상-합성 혼합(CAPMix) · `SYN-HFAIL` +난이도 가중 · `SYN-HINF` +영향 가중(IMPACT) ·
`SYN-HSEQ` +난이도·영향 결합 · `SYN-HSHUFF` 가중 무작위 대조 · `SYN-HMORE` +실제 정상 추가.
`B-G3` = 최종 PACE(정상 0–351), `B-MATCHED` = 신경망과 같은 정상 0–219로 학습한 PACE.
"""),
        md("## 1. 실행 환경과 원자료 확인"),
        code(SETUP + "\nimport torch\nprint('torch', torch.__version__)"),
        md("## 2. 합성 이상 학습 (학습 → 개발 판정 → 구성 고정)"),
        code("""
from kamp.synthetic_nn_train.pipeline import run_all as train_all
outcome = run_step("sup11_synthetic_nn_train", train_all)
print("개발 판정:", outcome["verdict"])
"""),
        md("## 3. 고정된 구성의 판독 (표 2-6, 표 3-3)"),
        code("""
import json
from kamp.synthetic_nn_read.pipeline import run_all as read_all
run_step("sup12_synthetic_nn_read", read_all)
d = ROOT / "outputs/sec2_synthetic_nn_read"
print("독립 재계산:", json.loads((d / "audit/independent_recomputation.json").read_text())["status"])
display(pd.read_csv(d / "analysis/retrospective_headline_by_mode.csv"))
display(pd.read_csv(d / "analysis/locked_headline.csv").query("budget == '6/120'"))
"""),
        md("## 4. 보고서 수치 대조표 (1·2부 전체)"),
        code("""
import kamp.report_numbers_supplementary as report_numbers
run_step("sup13_report_numbers", report_numbers.main)
table = pd.read_csv(ROOT / "outputs/report_numbers_supplementary.csv")
print(f"보고서 수치 {int(table.agrees.sum())}/{len(table)}개 일치")
display(table[["report_location", "item", "reported", "computed", "agrees"]])
"""),
        md("## 요약 보고서"),
        code("""
from IPython.display import Markdown
display(Markdown((ROOT / "outputs/sec2_synthetic_nn_read/REPORT.md").read_text()))
"""),
    ]
    out = {}
    for name, cells in (("RUN_PART1_comparisons.ipynb", part1), ("RUN_PART2_synthetic_nn.ipynb", part2)):
        nb = nbformat.v4.new_notebook()
        nb.cells = cells
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        out[name] = nb
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]))
    print(json.dumps({"built": sys.argv[1]}))
