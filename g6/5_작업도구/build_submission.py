"""Build the competition submission package from this repository.

The package is a renamed, reader-facing copy of the frozen pipeline: module, folder and
output-file names are rewritten by the fixed text map below (no logic is edited), the
entry notebook is written fresh in Korean, and data/raw is copied unchanged.

    python g6/5_작업도구/build_submission.py <empty target dir>

The target is then executed with nbconvert and compared against the repository outputs
by g6/5_작업도구/verify_submission.py.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import nbformat

REPO = Path(__file__).resolve().parents[2]
TEMPLATES = Path(__file__).resolve().parent / "package_templates"

#: repository module -> package module (logic unchanged)
MODULES = {
    "data_audit": "data_audit",
    "features": "features",
    "exp001_pipeline": "preprocessing_checks",
    "exp004_failure_readout": "pace_model",
    "exp003_r2_table": "baseline_models",
    "exp003b_r2_table_revised": "model_comparison",
    "exp010_robustness": "robustness",
    "exp011_backbone_decision": "earliness_interaction",
    "threshold_order_audit": "threshold_order_check",
    "exp022_pace_ablation": "ablation",
    "export_datasets": "export_datasets",
    "key_results": "key_results",
    "notebook_utils": "notebook_utils",
    "run_all_manifest": "run_all_manifest",
}

#: one-line Korean header put at the top of each package module
ROLES = {
    "data_audit": "원자료 읽기, 정밀도 통일, 중복 제거, 사이클(버스트) 분할, 데이터 진단, 학습/검증/테스트 분할표",
    "features": "사이클 처음 n개 샘플(0.1-0.3초)만 쓰는 인과 특징 15개",
    "preprocessing_checks": "전처리 점검: 수집 정밀도 누수 차단, 미래 정보 차단, 전류-진동 관계",
    "pace_model": "PACE 핵심: 마할라노비스 거리, 순차 경보 임계값, Platt 확률 보정, 오류 지도",
    "baseline_models": "기본 모델 정의와 학습, 테스트 예측 파일(test_predictions.csv) 생성",
    "model_comparison": "동일 조건 모델 비교: 공동 예산 임계값 규칙, 판정 시점 0.1-0.9초",
    "robustness": "강건성: 센서 채널 제거, 변수 중요도, 같은 날 운전변화 오경보",
    "earliness_interaction": "조기탐지-오경보 경계, 전류 x 진동 상호작용 격자",
    "threshold_order_check": "세 시점 임계값을 정하는 순서에 대한 민감도 점검",
    "ablation": "PACE 모듈별 기여 실험(모듈을 하나씩 끄고 재평가)",
    "export_datasets": "전처리 데이터(학습/검증/테스트 특징, 정제 샘플) CSV 저장",
    "key_results": "보고서 핵심 표 정리, 테스트 예측 파일 배치",
    "notebook_utils": "노트북 단계 실행과 상세 로그 저장",
    "run_all_manifest": "생성 결과 파일의 해시 기록(재현성 확인)",
}

#: ordered text map applied to every package source file (and, for verification, to the
#: repository outputs). Longer / more specific keys first.
TEXT_MAP: list[tuple[str, str]] = [
    # module names
    ("exp003b_r2_table_revised", "model_comparison"),
    ("exp003_r2_table", "baseline_models"),
    ("exp001_pipeline", "preprocessing_checks"),
    ("exp004_failure_readout", "pace_model"),
    ("exp010_robustness", "robustness"),
    ("exp011_backbone_decision", "earliness_interaction"),
    ("exp022_pace_ablation", "ablation"),
    ("threshold_order_audit", "threshold_order_check"),
    # summary folders
    ('"research" / "experiments" / "EXP-001"', '"outputs" / "summaries" / "preprocessing_checks"'),
    ('"research" / "experiments" / "EXP-003b"', '"outputs" / "summaries" / "model_comparison"'),
    ('"research" / "experiments" / "EXP-003"', '"outputs" / "summaries" / "baseline_models"'),
    ('"research" / "experiments" / "EXP-004"', '"outputs" / "summaries" / "pace_model"'),
    ('"research" / "experiments" / "EXP-010"', '"outputs" / "summaries" / "robustness"'),
    ('"research" / "experiments" / "EXP-011"', '"outputs" / "summaries" / "earliness_interaction"'),
    ("research/experiments/EXP-001/results.csv", "outputs/summaries/preprocessing_checks/results.csv"),
    ("research/experiments/EXP-003b/results.csv", "outputs/summaries/model_comparison/results.csv"),
    ("research/experiments/EXP-003/results.csv", "outputs/summaries/baseline_models/results.csv"),
    ("research/experiments/EXP-004/results.csv", "outputs/summaries/pace_model/results.csv"),
    ("research/experiments/EXP-010/results.csv", "outputs/summaries/robustness/results.csv"),
    ("research/experiments/EXP-011/results.csv", "outputs/summaries/earliness_interaction/results.csv"),
    ("research/experiments/EXP-*/results.csv", "outputs/summaries/*/results.csv"),
    # output folders
    ('"results" / "exp022" / "run1"', '"outputs" / "ablation"'),
    ('"results" / "g3"', '"outputs" / "tables"'),
    ('"results" / "g1"', '"outputs" / "data_diagnosis"'),
    ('"results" / "key_results"', '"outputs" / "key_results"'),
    ('"results" / "logs"', '"outputs" / "logs"'),
    ("results/g3/", "outputs/tables/"),
    ("results/g1/", "outputs/data_diagnosis/"),
    # data file
    ("split_manifest_v1.csv", "burst_split_manifest.csv"),
    # output file prefixes
    ("exp003b_", "compare_"),
    ("exp003_", "baseline_"),
    ("exp001_", "prep_"),
    ("exp004_", "pace_"),
    ("exp010_", "robust_"),
    ("exp011_", "early_"),
    ("exp005_", "repro_"),
]


def rewrite(text: str) -> str:
    for a, b in TEXT_MAP:
        text = text.replace(a, b)
    return text


def md(s: str):
    return nbformat.v4.new_markdown_cell(s.strip("\n"))


def code(s: str):
    return nbformat.v4.new_code_cell(s.strip("\n"))


def notebook() -> nbformat.NotebookNode:
    cells = [
        md("""
# KAMP 2026 과제 ③ — PACE 전체 실행 노트북

프레스 유압펌프 모터의 진동 2채널·전류 1채널 시계열로 **프레스 사이클 시작 0.3초 안에 이상을 경보**하는 PACE 모델을,
원자료에서 시작해 **전처리 → 학습 → 추론 → 결과 생성**까지 한 번에 실행합니다.

**실행 방법:** 메뉴 `Kernel → Restart & Run All` (약 8분, CPU만 사용, GPU 불필요)

| 단계 | 내용 | 결과 위치 |
|---|---|---|
| 1 | 실행 환경 기록, 원자료 무결성(SHA-256) 확인 | 화면 |
| 2 | 데이터 진단: 품질 점검, 프레스 사이클(버스트) 분할, 학습·검증·테스트 분할표 | `outputs/data_diagnosis/`, `data/processed/burst_split_manifest.csv` |
| 3 | 전처리 데이터 저장: 정제 샘플, 학습·검증·테스트 특징 | `data/processed/` |
| 4 | 전처리 점검: 수집 정밀도 누수 차단, 미래 정보 차단 확인 | `outputs/tables/prep_*` |
| 5 | PACE 학습: 정상 운전으로 거리 모델 적합, 경보 임계값, 확률 보정, 오류 지도 | `outputs/tables/pace_*` |
| 6 | 기본 모델 5종 학습, 테스트 예측 파일 생성 | `outputs/tables/baseline_*`, `test_predictions.csv` |
| 7 | 동일 조건 모델 비교 (0.1·0.2·0.3초 판정, 오경보 예산 2종) | `outputs/tables/compare_*` |
| 8 | 강건성: 센서 제거, 변수 중요도, 하루 중 운전변화 오경보 | `outputs/tables/robust_*` |
| 9 | 조기탐지–오경보 경계, 전류×진동 상호작용 격자 | `outputs/tables/early_*` |
| 10 | 임계값 탐색 순서 점검 | `outputs/tables/threshold_order_*` |
| 11 | 모듈별 기여 실험(ablation) | `outputs/ablation/` |
| 12 | 핵심 결과표 정리, 테스트 예측 파일 배치 | `outputs/key_results/`, `test_predictions.csv` |
| 13 | 재현성 기록: 생성 파일 해시 | `outputs/tables/run_all_manifest.csv` |

분석 로직은 모두 `src/kamp/`에 있고, 이 노트북은 순서대로 호출만 합니다.
각 단계의 상세 실행 기록은 `outputs/logs/`에 저장되며, 화면에는 단계별 완료 표시와 핵심 결과표만 나옵니다.
"""),
        md("""
## 1. 실행 환경과 원자료 확인

패키지 버전을 기록하고, 원자료 두 파일이 제출 시점의 SHA-256과 같은지 확인합니다. 다르면 여기서 멈춥니다.
"""),
        code("""
import hashlib
import pathlib
import platform
import sys

ROOT = pathlib.Path.cwd().parent if pathlib.Path.cwd().name == "notebooks" else pathlib.Path.cwd()
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
import numpy as np
import pandas as pd
import scipy
import sklearn
from IPython.display import display

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

print("python      :", platform.python_version())
print("numpy       :", np.__version__)
print("pandas      :", pd.__version__)
print("scikit-learn:", sklearn.__version__)
print("scipy       :", scipy.__version__)
print("matplotlib  :", matplotlib.__version__)

EXPECTED = {
    "press_data_normal.csv": "f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7",
    "outlier_data.csv": "9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e",
}
for name, want in EXPECTED.items():
    got = hashlib.sha256((ROOT / "data" / "raw" / name).read_bytes()).hexdigest()
    print(f"{name:24s} SHA-256 {'일치' if got == want else '불일치'}")
    assert got == want, f"{name}: 원자료가 제출 시점 파일과 다릅니다"

from kamp.notebook_utils import prepare_dirs, run_step
prepare_dirs()
"""),
        md("""
## 2. 데이터 진단

- 정밀도 통일: 두 파일은 저장 정밀도가 달라 샘플 하나로도 파일(=정상/이상)이 구분됩니다. 진동은 소수 넷째 자리, 전류는 공통 ADC 눈금으로 맞춥니다.
- 완전 중복 행 1개를 제거하고, 샘플 간격이 0.2초를 넘으면 새 프레스 사이클(버스트)로 나눕니다. 정상 599개, 이상 21개 사이클이 됩니다.
- 시간순 분할: 정상 사이클 0–351 학습, 352–471 임계값·보정용 검증, 472–598 테스트. 이상 21개는 7개씩 A·B·C 세 블록으로 나눕니다.
"""),
        code("""
import kamp.data_audit as data_audit

run_step("2_data_diagnosis", data_audit.main)
split = pd.read_csv(ROOT / "data" / "processed" / "burst_split_manifest.csv")
print("사이클 수:", split.groupby("recording").size().to_dict())
display(split.groupby(["recording", "split"]).agg(사이클=("burst_id", "size"), 샘플=("n_samples", "sum")))
"""),
        md("""
## 3. 전처리 데이터 저장

모델이 실제로 학습하고 평가받는 데이터를 CSV로 남깁니다. 특징은 각 사이클의 **처음 2·3·4개 샘플(0.1·0.2·0.3초)** 로만 계산한
채널별 5개 통계(평균, 표준편차, 최소, 최대, 평균 절대 차분)입니다. `label`은 평가에만 쓰고 모델 입력에는 넣지 않습니다.
"""),
        code("""
import kamp.export_datasets as export_datasets

display(run_step("3_export_datasets", export_datasets.main))
"""),
        md("""
## 4. 전처리 점검

정밀도 통일 뒤 샘플 하나로 파일을 구분할 수 없는지(수집 누수 차단), 판정 시점 이후 샘플을 지워도 특징이 같은지(미래 정보 차단)를 확인합니다.
"""),
        code("""
import kamp.preprocessing_checks as preprocessing_checks

run_step("4_preprocessing_checks", preprocessing_checks.main)
"""),
        md("""
## 5. PACE 학습

PACE = 고전 마할라노비스 거리(핵심 점수) + 팀이 설계한 모듈 4개
(① 정밀도 통일·사이클 분할, ② 0.1–0.3초 인과 특징, ③ 순차 공동 예산 경보, ④ 확률 보정·판단 보류).

정상 사이클 0–351만으로 평균과 공분산을 추정하고, 검증 정상 120개에서 0.1·0.2·0.3초 세 시점의 임계값을 **오경보 예산 하나를 나눠 쓰도록** 함께 정합니다.
예산은 엄격(120개 중 1회)과 주의(120개 중 6회) 두 단계입니다.
"""),
        code("""
import kamp.pace_model as pace_model

run_step("5_pace_model", pace_model.main)
"""),
        md("""
## 6. 기본 모델 학습과 테스트 예측 파일

비교용 기본 모델(진동 RMS 규칙, 채널별 z점수, Isolation Forest, 로지스틱 회귀, 그래디언트 부스팅)을 같은 데이터·같은 분할로 학습하고,
PACE의 테스트 예측 파일 `test_predictions.csv`를 만듭니다.
"""),
        code("""
import kamp.baseline_models as baseline_models

run_step("6_baseline_models", baseline_models.main);
"""),
        md("""
## 7. 동일 조건 모델 비교

모든 모델을 같은 분할, 같은 오경보 예산, 같은 순차 판정(0.1→0.2→0.3초)으로 평가합니다. 정상 테스트 127개 × 3폴드 = 381판정, 이상 21개.
"""),
        code("""
import kamp.model_comparison as model_comparison

run_step("7_model_comparison", model_comparison.main);
"""),
        md("""
## 8. 강건성

센서 한 채널을 뺐을 때, 특징을 섞었을 때(변수 중요도), 같은 날 다른 시간대의 정상 운전을 판정할 때(운전변화 오경보)를 측정합니다.
"""),
        code("""
import kamp.robustness as robustness

run_step("8_robustness", robustness.main);
"""),
        md("""
## 9. 조기탐지–오경보 경계와 변수 상호작용

판정을 앞당길수록 오경보가 어떻게 늘어나는지, 전류 수준 × 진동 수준 격자에서 오경보와 미탐이 어디에 모이는지 계산합니다.
"""),
        code("""
import kamp.earliness_interaction as earliness_interaction

run_step("9_earliness_interaction", earliness_interaction.main);
"""),
        md("""
## 10. 임계값 탐색 순서 점검

세 시점의 임계값을 정하는 순서를 바꿔도 결과가 얼마나 달라지는지 확인합니다.
"""),
        code("""
import kamp.threshold_order_check as threshold_order_check

run_step("10_threshold_order_check", threshold_order_check.main);
"""),
        md("""
## 11. 모듈별 기여 실험 (ablation)

완성된 PACE에서 모듈을 하나씩 끄고 같은 조건으로 다시 평가합니다. 모듈 4개를 모두 끈 "맨 마할라노비스"도 함께 비교합니다.
"""),
        code("""
import kamp.ablation as ablation

run_step("11_ablation", ablation.run, ROOT / "outputs" / "ablation")
"""),
        md("""
## 12. 핵심 결과

앞 단계의 결과 파일에서 보고서 핵심 표를 모아 `outputs/key_results/`에 저장하고, 테스트 예측 파일을 폴더 최상위에 둡니다.
"""),
        code("""
import kamp.key_results as key_results

key = run_step("12_key_results", key_results.main, ROOT / "outputs" / "ablation", ROOT)
"""),
        md("""
### 12-1. PACE vs 기본 모델 5종 (0.3초까지 순차 판정)
이상 21개 중 탐지 수, 정상 381판정 중 오경보 수, F1, 확률 오차(Brier, 낮을수록 좋음), 첫 경보 시점의 중앙값.
"""),
        code("""
display(key["1_model_comparison.csv"])
"""),
        md("""
### 12-2. 판정 시점별 탐지와 오경보
0.1초만 보고 판정하면 기본 모델도 PACE와 비슷하게 잡습니다. 판정 시점을 늘릴 때 오경보를 예산 안에 묶으면서 탐지를 늘리는 것이 PACE의 차이입니다.
"""),
        code("""
display(key["2_detection_by_decision_time.csv"])
"""),
        md("""
### 12-3. 정상 운전변화 오경보 (같은 날 다른 시간대)
같은 날 앞 시간 정상으로 학습해 뒤 시간 정상을 판정(정방향)하고, 반대로도(역방향) 판정합니다. 모든 판정 대상이 정상이므로 경보는 전부 오경보입니다.
"""),
        code("""
display(key["3_within_day_false_alarms.csv"])
"""),
        md("""
### 12-4. 센서 한 채널 제거
"""),
        code("""
display(key["4_sensor_removal.csv"])
"""),
        md("""
### 12-5. PACE 변수 중요도 (특징을 섞었을 때 AUROC 감소)
"""),
        code("""
display(key["5_feature_importance.csv"])
"""),
        md("""
### 12-6. 모듈별 기여 (ablation)
"""),
        code("""
display(key["6_module_ablation.csv"])
"""),
        md("""
### 12-7. 테스트 예측 파일 요약
`test_predictions.csv` 804행 = 오경보 예산 2종 × 3폴드 × (정상 테스트 127 + 이상 7). 4샘플보다 짧은 사이클은 0.3초 확률이 정의되지 않아 확률 칸이 비어 있습니다.
"""),
        code("""
display(key["7_test_prediction_summary.csv"])
"""),
        md("""
## 13. 재현성 기록

이 실행에서 만든 표·그림 파일의 해시를 기록합니다. 실행 시간 기록 3개를 뺀 나머지는 다시 실행해도 바이트 단위로 같아야 합니다.
"""),
        code("""
import kamp.run_all_manifest as run_all_manifest

man = run_step("13_manifest", run_all_manifest.build_manifest, ROOT)
same = int((man.determinism == "must_be_identical").sum())
print(f"해시 기록 {len(man)}개: 재실행 시 동일해야 하는 결과 {same}개, 실행 시간 기록 {len(man) - same}개")
"""),
    ]
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nb.metadata["language_info"] = {"name": "python"}
    return nb


def build(target: Path) -> None:
    target = Path(target)
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"target {target} is not empty")
    (target / "src" / "kamp").mkdir(parents=True)
    (target / "data" / "raw").mkdir(parents=True)
    (target / "data" / "processed").mkdir(parents=True)

    (target / "src" / "kamp" / "__init__.py").write_text(
        '"""PACE pipeline for KAMP 2026 task 3 (press hydraulic-pump early warning)."""\n',
        encoding="utf-8")
    for old, new in MODULES.items():
        src = (REPO / "src" / "kamp" / f"{old}.py").read_text(encoding="utf-8")
        header = f"# 역할: {ROLES[new]}\n"
        (target / "src" / "kamp" / f"{new}.py").write_text(header + rewrite(src), encoding="utf-8")

    for name in ("press_data_normal.csv", "outlier_data.csv"):
        shutil.copyfile(REPO / "data" / "raw" / name, target / "data" / "raw" / name)
    shutil.copyfile(REPO / "data" / "processed" / "split_manifest_v1.csv",
                    target / "data" / "processed" / "burst_split_manifest.csv")

    for name in ("README.md", "requirements.txt", "environment.yml"):
        shutil.copyfile(TEMPLATES / name, target / name)
    shutil.copyfile(TEMPLATES / "data_README.md", target / "data" / "README.md")

    nbformat.write(notebook(), target / "RUN_ALL.ipynb")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
    print("built", sys.argv[1])
