# KAMP 2026 과제 ③ — PACE: 이상 이력 없이 0.3초 안에 경보하는 프레스 유압펌프 조기경보

**PACE**(Prefix-Aware Calibrated Early-warning)는 고전 **마할라노비스 거리**를 핵심 점수로 쓰고, 팀이 설계한 **모듈 4개**를 결합한
프레스 사이클 단위 조기경보 모델입니다. 정상 운전 기록만으로 학습하며, 사이클 시작 0.1·0.2·0.3초에 순서대로 판정해
이상 확률과 경보 등급(엄격/주의)을 냅니다.

| 모듈 | 역할 |
|---|---|
| ① 정밀도 통일 · 사이클 분할 | 두 파일의 저장 정밀도 차이로 정상/이상이 구분되는 누수 차단, 프레스 사이클 단위로 판단 |
| ② 0.1–0.3초 인과 특징 | 사이클 처음 2·3·4샘플만으로 15개 특징 계산, 미래 샘플 사용 없음 |
| (핵심 점수) 마할라노비스 거리 | 정상 352개 사이클의 평균·공분산으로 "정상에서 벗어난 정도" 계산 (기존 기법) |
| ③ 순차 공동 예산 경보 | 0.1·0.2·0.3초 세 번의 판정이 오경보 예산 하나를 나눠 씀, 엄격(1/120)·주의(6/120) 2단 |
| ④ 확률 보정 · 판단 보류 | 점수를 이상 확률로 보정(Platt), 정보가 부족한 짧은 사이클은 판단 보류 |

**결과** (테스트: 정상 127개 사이클 × 3폴드 = 381판정, 이상 기록 1개를 나눈 21개 사이클)
- 이상 21개 중 18개 경보, 정상 381판정 중 오경보 0건, F1 0.923, 확률 오차 Brier 0.0084
- 경보한 18개 중 12개는 사이클 시작 0.1초, 4개는 0.2초, 2개는 0.3초에 경보
- 기본 모델 5종 중 최고: F1 0.833 (Isolation Forest, 주의 예산)

## 1. 제출 구성

| 대회 요구 항목 | 위치 |
|---|---|
| 소스코드 | `RUN_ALL.ipynb`(실행 진입점), `src/kamp/`(분석 로직) |
| requirements.txt / environment.yml | `requirements.txt`, `environment.yml` |
| 학습용 데이터 | `data/raw/`(원자료), `data/processed/train_features.csv`(학습), `valid_features.csv`(검증) |
| README | 이 파일, 데이터 설명은 `data/README.md` |
| 테스트데이터 예측결과 | `test_predictions.csv` (테스트 데이터 입력은 `data/processed/test_features.csv`) |

```text
KAMP_PACE_submission/
├─ README.md
├─ RUN_ALL.ipynb                  실행 진입점 (Kernel → Restart & Run All)
├─ requirements.txt
├─ environment.yml
├─ test_predictions.csv           테스트데이터 예측결과
├─ data/
│  ├─ README.md                   데이터·전처리·특징 설명
│  ├─ raw/                        주최 원자료 2개 (수정 없음)
│  └─ processed/                  전처리 결과: 분할표, 정제 샘플, 학습·검증·테스트 특징
├─ src/kamp/                      분석 로직
└─ outputs/
   ├─ key_results/                보고서 핵심 표 7개 (한글 열 이름)
   ├─ data_diagnosis/             데이터 진단 표
   ├─ tables/                     단계별 상세 결과표·그림
   ├─ ablation/                   모듈별 기여 실험 결과
   ├─ summaries/                  단계별 점검 요약
   └─ logs/                       단계별 상세 실행 기록
```

### 코드 구성 (`src/kamp/`)

| 파일 | 내용 |
|---|---|
| `data_audit.py` | 원자료 읽기, 정밀도 통일, 중복 제거, 사이클 분할, 품질 진단, 분할표 |
| `features.py` | 0.1–0.3초 인과 특징 15개 |
| `export_datasets.py` | 전처리 데이터(학습·검증·테스트) 저장 |
| `preprocessing_checks.py` | 수집 누수·미래 정보 차단 점검 |
| `pace_model.py` | **PACE 핵심**: 마할라노비스 거리, 순차 경보 임계값, Platt 확률 보정 |
| `baseline_models.py` | 기본 모델 5종 정의·학습, 테스트 예측 파일 생성 |
| `model_comparison.py` | 동일 조건 비교: 공동 예산 임계값 규칙, 판정 시점 0.1–0.9초 |
| `robustness.py` | 센서 제거, 변수 중요도, 하루 중 운전변화 오경보 |
| `earliness_interaction.py` | 조기탐지–오경보 경계, 전류×진동 상호작용 격자 |
| `threshold_order_check.py` | 임계값 탐색 순서 민감도 점검 |
| `ablation.py` | 모듈별 기여 실험 |
| `key_results.py` | 보고서 핵심 표 정리 |
| `notebook_utils.py`, `run_all_manifest.py` | 실행 기록, 결과 파일 해시 기록 |

## 2. 실행 방법

```bash
conda env create -f environment.yml
conda activate kamp2026
jupyter notebook RUN_ALL.ipynb
# 메뉴: Kernel → Restart & Run All
```

- 소요 시간: 약 8분 (CPU, GPU 불필요)
- 화면 없이 실행: `jupyter nbconvert --to notebook --execute RUN_ALL.ipynb --ExecutePreprocessor.timeout=3600 --output RUN_ALL_executed.ipynb`
- 실행하면 `data/processed/`, `outputs/`, `test_predictions.csv`가 원자료에서 다시 만들어집니다.

## 3. 테스트데이터 예측결과 `test_predictions.csv`

**테스트 데이터.** 주최 측 파일은 정상 기록과 이상 기록 두 개이며 별도의 테스트 파일은 없습니다. 그래서 학습 전에 시간순으로 떼어 둔
정상 사이클 472–598(127개)과 이상 사이클 21개를 테스트로 고정했습니다(`data/processed/test_features.csv`).

**행 구성.** 804행 = 오경보 예산 2종(엄격 1/120, 주의 6/120) × 3폴드 × (정상 테스트 127 + 이상 7). 이상 21개는 폴드마다 7개씩, 세 폴드에서 한 번씩 평가됩니다.

| 열 | 의미 |
|---|---|
| `burst_id` | 사이클 ID (N=정상 기록, A=이상 기록 + 번호) |
| `recording`, `split` | 원 기록(normal/abnormal)과 분할 이름 |
| `regime`, `load_proxy` | 진폭 운전 구간, 전류 수준 구분 — 오류 분석용, 모델 입력 아님 |
| `n_samples` | 사이클 길이(샘플 수, 0.1초 간격) |
| `true_label` | 정답(정상 0 / 이상 1) — 평가용, 모델 입력 아님 |
| `detector`, `decision_prefix_n` | 모델(B = PACE), 최종 판정 샘플 수 4(= 0.3초) |
| `fold`, `operating_point` | 폴드 번호, 오경보 예산 |
| `score_at_decision_n` | 0.3초 시점 마할라노비스 거리 |
| `predicted_probability` | 이상 확률 (Platt 보정) |
| `probability_target`, `probability_status`, `probability_source` | 확률의 정의와 산출 방식 |
| `alarm` | 0.1·0.2·0.3초 순차 판정 중 한 번이라도 경보했는지 |
| `first_alarm_prefix_n`, `first_alarm_seconds` | 첫 경보 시점(샘플 수 / 초) |
| `abstained` | 판단 보류(1샘플 사이클) |
| `unit` | 집계 단위 = 사이클 |

- 확률이 빈 14행: 확률은 4샘플(0.3초) 점수로 정의되므로 4샘플보다 짧은 사이클(N530·N554·A005)은 확률이 비어 있습니다. A005는 3샘플 사이클로, 0.1초에 경보했습니다.
- `predicted_probability`는 "이 사이클이 이상 기록에서 왔을 추정 확률"입니다. 보정에 쓴 이상 사이클이 폴드당 7개라 현장 고장 확률로 해석하지 않습니다.

## 4. 재현성

- 원자료 SHA-256을 노트북 첫 단계에서 확인합니다(`data/README.md`).
- PACE 핵심(마할라노비스 거리, 임계값, Platt 보정)은 난수를 쓰지 않습니다. 난수를 쓰는 기본 모델(Isolation Forest, 그래디언트 부스팅)은 고정 시드 3개 평균입니다.
- 노트북을 두 번 실행하면 실행 시간 기록 3개를 뺀 모든 결과 파일이 바이트 단위로 같습니다(`outputs/tables/run_all_manifest.csv`).
- 검증 환경: Linux, Python 3.11.17, 위 패키지 버전.

## 5. 해석 범위

- 이상 데이터는 이상 기록 1개를 21개 사이클로 나눈 것이므로 "이상 기록 1개, 21개 사이클 중 k개"로 읽습니다.
- 정상·이상 기록의 수집 날짜가 달라, 전류 특징의 기여에는 수집 조건 차이가 섞여 있을 수 있습니다.
- 0.1–0.3초는 사이클 안의 관측 시간이며 고장 몇 분 전 예측을 뜻하지 않습니다.
- `outputs/tables/`의 상세 표에는 개발 과정에서 함께 검토한 공분산 변형 모델(B_MCD)의 결과도 들어 있습니다. 보고서 비교에는 쓰지 않았습니다.
