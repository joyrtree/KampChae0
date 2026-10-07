# KAMP 2026 과제 ③ — PACE: 정상 운전 학습 기반 프레스 유압펌프 조기경보

**PACE**(Prefix-Aware Calibrated Early-warning)는 고전 마할라노비스 거리를 핵심 점수로 쓰고, 우리 팀이 설계한 모듈 4개
(① 정밀도 통일·버스트 분할, ② 인과 프리픽스 특징, ④ 순차 공동 예산 경보, ⑤ Platt 확률 보정·판단 보류)를 결합한
프레스 사이클(버스트) 단위 조기경보 모델입니다. 정상 운전 기록만으로 학습하고, 사이클 시작 0.1·0.2·0.3초 안에
이상 확률과 경보를 냅니다.

- 결과 요약(시험 정상 381판정, 이상 기록 1개 21버스트): 탐지 18/21, 오경보 0/381, F1 0.9231, Brier 0.0084, 탐지 18건 중 12건을 0.1초에 경보
- 자세한 방법·결과·한계: 최종 보고서 제2장(모델), 제3장(오류분석), 제6장(재현성)

## 1. 제출 구성 (대회 요구 항목 대응)

| 요구 항목 | 위치 |
|---|---|
| 소스코드 | `notebooks/RUN_ALL.ipynb`(진입점), `src/kamp/*.py`(전처리·특징·모델·평가 로직) |
| requirements.txt / environment.yml | `requirements.txt`, `environment.yml` (Python 3.11.15, CPU 전용) |
| 학습용 데이터 | `data/raw/press_data_normal.csv`, `data/raw/outlier_data.csv` (주최 제공 원본, 수정 없음), `data/processed/split_manifest_v1.csv`(시간순 분할표) |
| README | 이 파일 |
| 테스트데이터 예측결과 파일 | `test_predictions.csv` (= `results/g3/test_predictions.csv`, 노트북이 다시 생성) |

```text
KAMP_PACE_submission/
├─ README.md
├─ requirements.txt
├─ environment.yml
├─ test_predictions.csv          테스트데이터 예측결과
├─ data/raw/                     원자료 2개 + SHA-256 기록(README.md)
├─ data/processed/               split_manifest_v1.csv
├─ src/kamp/                     분석 로직 전부 (노트북에는 로직 없음)
├─ notebooks/RUN_ALL.ipynb       진입점: Kernel → Restart & Run All
├─ results/g1/                   데이터 진단 결과(1장)
├─ results/g3/                   비교표·오류분석·그림·예측 파일·출력 매니페스트 (노트북이 다시 생성)
├─ results/exp022/               PACE 모듈 ablation 결과 (보고서 표 2-4)
└─ research/experiments/         실험별 설명(README/카드/보고서)과 결과표
```

## 2. 실행 방법

### 2.1 Anaconda + Jupyter Notebook (대회 지정 환경)

```bash
conda env create -f environment.yml
conda activate kamp2026
jupyter notebook notebooks/RUN_ALL.ipynb
# 메뉴: Kernel → Restart & Run All
```

노트북은 `notebooks/` 폴더에서 열어도, 제출 폴더 최상위에서 열어도 경로를 자동으로 잡습니다.

### 2.2 화면 없이 한 번에 실행 (선택)

```bash
cd notebooks
jupyter nbconvert --to notebook --execute RUN_ALL.ipynb --ExecutePreprocessor.timeout=3600 --output RUN_ALL_executed.ipynb
```

### 2.3 모듈 ablation (보고서 표 2-4, 약 4초)

```bash
# 제출 폴더 최상위에서
PYTHONPATH=src python -m kamp.exp022_pace_ablation --out results/exp022/run1
```

Windows PowerShell: `$env:PYTHONPATH="src"; python -m kamp.exp022_pace_ablation --out results/exp022/run1`

### 2.4 소요 시간

- `RUN_ALL.ipynb` 전체: 약 8분 (2026-10-07 측정: 7분 39초, CPU 전용 Linux, Python 3.11.17. 대부분은 비교 모델 7종 × 3폴드 × 여러 판정 시점 반복 계산)
- ablation: 약 4초

## 3. 노트북이 하는 일 (위에서 아래로)

| 순서 | 모듈 | 내용 | 출력 |
|---|---|---|---|
| 0 | (노트북 셀) | 패키지 버전 기록, 원자료 SHA-256 확인(불일치 시 중단) | 화면 출력 |
| 1 | `kamp.exp001_pipeline` | 정밀도 통일 → 중복행 제거 → 버스트 분할(간격 > 0.2초, 정상 599 / 이상 21) → 인과 프리픽스 특징 v_n → 분할표 결합, 누수·인과성 점검 | `results/g3/exp001_*` |
| 2 | `kamp.exp004_failure_readout` | PACE 핵심(모델 B) 학습: 정상 0–351로 마할라노비스 적합, 검증 120버스트로 임계값, 실패 지도 | `results/g3/exp004_*` |
| 3 | `kamp.exp003_r2_table` | 7개 모델 비교(역사 규칙)와 **테스트 예측 파일** 생성 | `results/g3/exp003_*`, `results/g3/test_predictions.csv` |
| 4 | `kamp.exp003b_r2_table_revised` | 7개 모델 비교(현재 규칙 = 순차 공동 예산 경보) | `results/g3/exp003b_*` |
| 5 | `kamp.exp010_robustness` | 센서 제거, 순열 중요도, 하루 내 운전변화 대조 | `results/g3/exp010_*` |
| 6 | `kamp.exp011_backbone_decision` | 개발 데이터만으로 본 백본 선택 감사, 조기탐지–오경보 경계 | `results/g3/exp011_*` |
| 7 | `kamp.threshold_order_audit` | 임계값 탐색 순서 민감도 진단 | `results/g3/threshold_order_*` |
| 8 | `kamp.run_all_manifest` | 생성 파일 전부의 md5와 결정성 분류 | `results/g3/run_all_manifest.csv` |

## 4. 테스트데이터 예측결과 파일 `test_predictions.csv`

**테스트 데이터의 정의.** 주최 측이 제공한 파일은 정상 기록(`press_data_normal.csv`)과 이상 기록(`outlier_data.csv`) 두 개이며,
별도의 테스트 파일은 없습니다. 그래서 학습 전에 시간순으로 나눈 아래 구간을 테스트로 고정했습니다(`data/processed/split_manifest_v1.csv`).

- 정상: 정상 기록의 마지막 구간 버스트 472–598 (127버스트). 학습 0–351, 임계값 검증 352–471과 겹치지 않음
- 이상: 이상 기록 21버스트를 연속 7개씩 블록 A·B·C로 나눠 3폴드로 교대 사용(각 폴드에서 지도학습 비교모델용·확률 보정용·보고용 블록을 서로 다르게 배정, PACE는 이상 데이터로 학습하지 않음)

**행 구성.** 804행 = 운영점 2개(엄격 1/120, 주의 6/120) × 3폴드 × (시험 정상 127 + 이상 보고 블록 7). 이상 21버스트는 폴드마다 한 번씩 보고됩니다.

| 열 | 의미 |
|---|---|
| `burst_id` | 버스트 ID (N=정상 기록, A=이상 기록 + 번호) |
| `recording`, `split` | 원 기록(normal/abnormal)과 분할 이름 |
| `regime`, `load_proxy` | 진폭 운전 구간(R_LOW 등)과 전류 수준 대리변수 — 오류분석용, 모델 입력 아님 |
| `n_samples` | 버스트 길이(샘플, 0.1초 간격) |
| `true_label` | 평가용 정답(정상 0 / 이상 1). 모델 입력으로 쓰지 않음 |
| `detector`, `decision_prefix_n` | 모델 B(PACE 핵심), 판정 프리픽스 n = 4 (0.3초) |
| `fold`, `operating_point` | 폴드 번호(1–3), 오경보 예산(1/120 = 0.83% 또는 6/120 = 5.00%) |
| `score_at_decision_n` | 4샘플 시점의 마할라노비스 거리 점수 |
| `predicted_probability` | 이상 확률(Platt 보정, 4샘플 점수 기준) |
| `probability_target`, `probability_status`, `probability_source` | 확률의 정의·상태·출처 |
| `alarm` | 0.1·0.2·0.3초 순차 판정 중 한 번이라도 경보했는지 |
| `first_alarm_prefix_n`, `first_alarm_seconds` | 첫 경보 시점(샘플 수 / 초) |
| `abstained` | 판단 보류 여부(샘플이 너무 짧은 버스트) |
| `unit` | 집계 단위 = burst |

결과: 두 운영점 모두 이상 21버스트 중 18개 경보, 시험 정상 381판정 중 경보 0건.

**확률이 비어 있는 14행.** 확률은 4샘플(0.3초) 점수 기준으로 정의되어 4샘플 미만 버스트는 확률이 비어 있습니다.
N530(1샘플, 판단 보류) 6행, N554(3샘플, 경보 없음) 6행, A005(3샘플) 2행입니다. A005는 0.1초에 경보했지만 4샘플 확률은
정의되지 않습니다. 확률 정의를 결과를 본 뒤에 바꾸지 않기 위해 비워 두었습니다.

**확률 해석 주의.** `predicted_probability`는 "이 버스트가 이상 기록에서 왔을 추정 확률"입니다. 보정 표본이 작아
(폴드당 이상 양성 약 7개) 현장 고장 확률로 해석하지 않습니다.

**참고.** 이 파일은 EXP-003 모듈(역사 임계값 규칙)이 씁니다. 모델 B·n = 4에서 현재 규칙(EXP-003b)과 804행 모두 동일함을 확인했고,
모듈 ablation(표 2-4)에서도 두 규칙의 탐지·오경보 수가 같습니다.

## 5. 재현성

- 결정성: 노트북을 깨끗한 커널로 두 번 실행하면 생성 파일 121개 중 결정적 파일 118개가 md5까지 동일합니다.
  나머지 3개(`exp003_runtime.csv`, `exp010_runtime.csv`, `exp011_runtime_determinism.csv`)는 실행 시간 기록이라 매번 다릅니다.
  분류는 `results/g3/run_all_manifest.csv`에 있습니다.
- 데이터 무결성: 노트북 첫 셀이 원자료 SHA-256을 확인합니다.
  - `press_data_normal.csv` `f2d61cb3b3108f49a3305d2966b3a31f26942ac8af8ffc9eb531b432b945b0a7`
  - `outlier_data.csv` `9fad8c238e63dba3257d8be32a32362548955c772171a95c0d2af61b0435ed2e`
- 난수: PACE 핵심(마할라노비스·임계값·Platt)은 난수를 쓰지 않습니다. 난수를 쓰는 비교 모델(B_MCD, Isolation Forest, GB)은 코드에 고정된 시드 3개로 반복합니다.
- 실행 환경: 고정 버전은 Python 3.11.15이며, 제출 직전 이 폴더 사본을 Python 3.11.17 + 동일 패키지 버전으로 처음부터 실행해 확인했습니다.
  GPU는 필요 없습니다.

## 6. 모델 입력에 쓰지 않는 것

라벨(`Equipment_state`), 타임스탬프 절댓값·날짜, 파일 이름, 행 번호, 판정 시점 이후 샘플은 모델 입력에 들어가지 않습니다.
스케일러·임계값·보정은 모두 학습/검증 구간에서만 적합합니다.

## 7. 해석 한계

- 이상 데이터는 한 번의 이상 기록(21버스트)입니다. "이상 기록 1개, 21버스트 중 k개"로 읽어야 합니다.
- 정상·이상 기록은 수집 날짜가 달라, 이 데이터만으로 고장 정보와 수집 조건 차이를 완전히 분리할 수 없습니다.
- 0.1–0.3초는 사이클 안의 관측 시간이며 고장 몇 분 전 예측을 뜻하지 않습니다.
