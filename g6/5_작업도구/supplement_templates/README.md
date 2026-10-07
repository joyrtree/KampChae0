# KAMP 2026 과제 ③ — PACE 보충 실험 패키지

최종보고서 1~5장에는 메인 제출 노트북(`KAMP_PACE_submission/RUN_ALL.ipynb`)이 만들지 않는 실험과 수치가 있습니다.
합성 이상으로 학습한 신경망 10구성(표 2-6), 개선 후보(표 2-7a), 주입 변화 감도(표 3-3), 시간축 점검(1.2절),
재검사 재생 계산(4.2절), 오경보 예산 곡선(그림 4-1) 등입니다. 이 패키지는 그 코드와 결과를 **보고서의 표·절 이름으로**
모은 것이며, 원자료부터 다시 실행할 수 있습니다.

- PACE 모델(점수·임계값·특징·보정)은 메인 패키지와 **같은 코드**입니다. 여기서 바뀌는 모델은 없습니다.
- 보고서의 핵심 결과(표 2-4, 2-5, 2-7, 3-1, 3-2, 그림 2-1·2-4·2-5·3-1·3-2, 테스트 예측 파일)는 메인 패키지가 만듭니다.
- 이 패키지의 수치 58개를 보고서 값과 대조한 표: `outputs/report_numbers_supplementary.csv` (58/58 일치).

## 1. 실행 방법

| 노트북 | 환경 | 시간 | 내용 |
|---|---|---|---|
| `RUN_PART1_comparisons.ipynb` | `environment.yml` (메인 패키지와 같음, Python 3.11) | 약 2분 | 1.2·1.5절, 표 2-7a(신경망 제외), 2.8절, 3.3·3.6절, 4.2·4.3·4.7절, 6.3절 |
| `RUN_PART2_synthetic_nn.ipynb` | `environment_synthetic_nn.yml` (PyTorch, Python 3.12) | 약 30분 | 2.7절 표 2-6, 3.5절 표 3-3, 3.6절 미탐 길이 |

```bash
conda env create -f environment.yml && conda activate kamp2026
jupyter nbconvert --to notebook --execute RUN_PART1_comparisons.ipynb --inplace     # 또는 Kernel → Restart & Run All
conda env create -f environment_synthetic_nn.yml && conda activate kamp2026-synthetic-nn
jupyter nbconvert --to notebook --execute RUN_PART2_synthetic_nn.ipynb --inplace
```

CPU만 씁니다. 노트북은 실행이 끝난 상태로 들어 있어, 실행하지 않고도 결과를 볼 수 있습니다.

## 2. 보고서 위치 → 결과 폴더

| 보고서 위치 | 내용 | 결과 폴더 (`outputs/`) | 핵심 파일 | 코드 (`src/kamp/`) |
|---|---|---|---|---|
| 1.1절 표 1-2, 1.5절 | 전류 0.6 Hz 성분 65%, 전류-진동 기울기 0.687 / −0.303, 진동 상관 +0.368 → −0.381 | `sec1_channel_relations/` | `channel_relations.csv` | `data_relations.py` |
| 1.2절, 표 1-3 | 샘플 간격, 분할 기준 0.11–1.54초, 시작 간격 7.96초, 50샘플 상한, 데이터 없는 시간 57%, 사이클 누락 7곳, 끊김 27곳, 545/599, 불규칙 버스트의 점수(11.97 vs 12.52)·경보 | `sec1_time_axis_check/` | `cycle_structure_summary.csv`, `irregular_bursts_scores_and_alarms.csv` | `time_axis_check.py` |
| 2.7절 표 2-6 | 합성 이상 학습 신경망 10구성 vs PACE: AUROC(시드 범위), 엄격·주의 탐지(정상 경보) | `sec2_synthetic_nn_read/analysis/` | `threshold_free.csv`, `retrospective_headline.csv`, `retrospective_headline_by_mode.csv` | `synthetic_nn_read/` |
| 2.7절 단계 0~⑤, 판정 | 합성 데이터 생성, 학습(3시드), 개발 정상 손실 0.473/0.487/0.528, 정상 경보 3.67 vs 3.67 등, 개발 판정 | `sec2_synthetic_nn_train/sequential/` | `normal_loss_priority_summary.csv`, `development_verdict.json` | `synthetic_nn_train/` |
| 2.7절 단계 ② (첫 실험) | 직접 구현한 LfF의 가중 쏠림(정상 약 800–920 vs 합성 약 3,700), 정상 출력 0.77–0.81 | `records/synthetic_nn_first_study/` (기록, 재실행 대상 아님) | `training_history.csv` | — |
| 2.8절 표 2-7a 앙상블 | 채널별 합집합: 3개를 0.1초 앞당김, 운전변화 경보 8 → 26/176 | `sec2_channel_union_ensemble/` | `dx1_within_day_forward.csv`, `dx1_union_vs_B_per_burst.csv` | `channel_union_ensemble.py` |
| 2.8절 표 2-7a 부하·운전모드, 특징 보강 | 부하 조건화·모드 분기(전제 단계 기각, 부하 축 기여 0.23), 전류 형상·원시 샘플 거리·단일 샘플 영향 제거 | `sec2_load_mode_feature_variants/` | `premise_summary.csv`, `full_reads.csv`, `full_verdicts.csv` | `candidate_premise_checks.py`, `candidate_full_reads.py` |
| 2.8절 표 2-7a 공분산, 4.7절 | 축소 추정(Ledoit-Wolf): 20번 상실, 운전변화 22 → 33/176; 학습 구간을 솎거나 줄였을 때 | `sec2_covariance_shrinkage/` | `verdict.json`, `within_day_normal_fp.csv`, `diagnostic_training_amount.csv` | `covariance_shrinkage.py` |
| 2.8절 표 2-7a 적응형 기준, 3.3절 | 정상 중심 실시간 추적: 운전변화 8 → 8, 지속 이상 탐지 손실; 평균 이동이 설명하는 몫 7–17% | `sec2_adaptive_center_tracking/run1/` | `normal_false_alarms.csv`, `criteria.csv`, `mean_shift_EOF.csv` | `adaptive_center_tracking.py` |
| 2.8절 표 2-7a 시점 결합, 4.3절 그림 4-1, 4.2절 | 시점별 점수 누적: 운전변화 8 → 2, 주입 탐지 248 → 63/4,008, 20번 상실; 오경보 예산 곡선; 주입 전류 변화 53 → 112/334 | `sec2_sequential_score_accumulation/run1/` | `budget_curve.csv`, `single_shot_rates.csv`, `real_pairs_summary.csv` | `sequential_score_accumulation.py` |
| 2.2·2.8절, 표 4-2, 3.3절, 3.6절, 6.3절 | 임계값 조합 약 150만 개 전수 확인(더 낮출 조합 없음, 엄격 3개·주의 20개), 같은 날 경보(8·22·2·5/176), 임계값 0/44·2/44, 첫 경보 점수/임계값 중앙 7.0배, 미탐 최대비 0.28·0.62·0.40, 독립 재계산 22/22 | `sec2_operating_point_audit/` | `run1/A5_dominance.csv`, `run1/A9_within_day_report.csv`, `run1/A10_*.csv`, `independent_recomputation.json` | `operating_point_audit.py` |
| 3.5절 표 3-3 | 주입 변화 종류·강도별 탐지율(PACE, 정상 0–219), 센서 이득 +2% 6/59 | `sec2_synthetic_nn_read/analysis/` | `locked_headline.csv` (`B-MATCHED` 행) | `synthetic_nn_read/` |
| 3.6절 표 3-4 | 미탐이 모인 길이 20–39샘플 사이클(3/5 vs 0/16) | `sec2_synthetic_nn_read/analysis/` | `condition_slices.csv` (`B-G3`, `length_bin`) | `synthetic_nn_read/analysis.py` |
| 4.2절 | 주의 전용 경보 14/176·3/176, 재검사 재생 계산(엄격 8 → 확정 0, 주의 3쌍, 확정 지연 8.8초), 시간당 경보 부하 | `sec4_alarm_recheck_replay/` | `within_day_consecutive_alarms.csv`, `abnormal_confirmation_delay.csv`, `alarm_load_per_hour.csv` | `alarm_recheck_replay.py` |
| 1~6장 | 위 수치 전체를 결과 파일에서 다시 읽은 대조표 | `outputs/` | `report_numbers_supplementary.csv` | `report_numbers_supplementary.py` |

표 2-7a의 강건 추정(MCD) 줄과 표 2-7의 모듈 대조는 메인 패키지(`outputs/tables/baseline_*`, `outputs/ablation/`)에 있습니다.

## 3. 결과 파일 속 이름과 보고서 용어

결과 파일의 열·행 이름은 실험을 돌릴 때의 식별자를 그대로 둡니다(바꾸면 저장소 기록과 대조할 수 없기 때문). 대응은 다음과 같습니다.

| 파일 속 이름 | 보고서 용어 |
|---|---|
| `B`, `B-G3` | PACE (정상 0–351로 학습한 최종 모델) |
| `B-MATCHED` | 신경망과 같은 정상 0–219로 학습한 PACE |
| `SYN-OCE` / `SYN-OVCE` / `SYN-OLFF` | 합성 기본 신경망 / + 관측 가시성 / 난이도 재가중 신경망(LfF) |
| `SYN-HOFF` / `SYN-HCAP` / `SYN-HFAIL` / `SYN-HINF` | 출력층 재학습 / + 정상-합성 혼합(CAPMix) / + 난이도 가중 / + 영향 가중(IMPACT) |
| `SYN-HSEQ` / `SYN-HSHUFF` / `SYN-HMORE` | + 난이도·영향 결합 / 가중 무작위 대조 / + 실제 정상 추가 |
| `B-LW`, `B-DROP2` | 공분산 축소 추정(Ledoit-Wolf) 후보, 설명용 대조(작은 두 방향 제거) |
| `B-TRACK`, `NOGUARD` | 적응형 기준(보호 장치 포함), 보호 장치 없는 대조 |
| `B-SEQ`, `B-MONO` | 시점 결합(점수 누적), 단조 대조 |
| `union` (DX-1) | 채널별 합집합 앙상블 |
| `I1`·`I2` / `I3`·`I4`·`I5` | 부하 조건화·운전모드 분기 / 전류 형상·원시 샘플 거리·단일 샘플 영향 제거 |
| `SC-P01` / `SC-P02` / `SC-P04` / `SC-P03` | 주입 변화: 전류 수준 이동 / 진동 AI1 수준 이동 / 진동 AI0 세 번째 샘플 변화(학습 밖 유형) / 센서 이득 +2%(정상으로 취급) |
| `n2`·`n3`·`n4`, `k2`·`k3`·`k4` | 사이클 시작 0.1·0.2·0.3초 판정(처음 2·3·4샘플) |
| `1/120`, `6/120` | 엄격·주의 오경보 예산 |
| `forward` / `backward` (`reverse`) | 같은 날 운전변화 대조 정방향 / 역방향 |
| `A1`~`A10` (운영점 점검), `V*` (실행 전 검증), `criteria`·`verdict` | 미리 정한 점검 항목, 미리 정한 판정 기준과 결과(`KILL` = 기준 미달로 기각, PACE 유지) |

## 4. 폴더 구조

```text
KAMP_PACE_supplementary/
├─ README.md
├─ RUN_PART1_comparisons.ipynb      보충 실험 ① (약 2분)
├─ RUN_PART2_synthetic_nn.ipynb     보충 실험 ② 합성 이상 학습 신경망 (약 30분, PyTorch)
├─ requirements.txt · environment.yml                          ① 환경 (메인 패키지와 같음)
├─ requirements_synthetic_nn.txt · environment_synthetic_nn.yml ② 환경
├─ data/raw/                        주최 원자료 2개 (메인 패키지와 같은 파일, SHA-256 확인)
├─ data/processed/                  사이클 분할표 (메인 패키지와 같은 파일)
├─ inputs/main_package_tables/      메인 패키지 결과표 6개 (운영점 점검·합성 학습 브리지가 읽음)
├─ configs/                         합성 학습 프로토콜, 참고 논문 코드 출처
├─ preregistration/                 실험 전에 고정한 실험 카드·판독 규칙 (3개 실험은 SHA-256을 실행 시 확인)
├─ records/                         개발 저장소 기록: 원 참조 대조 결과, 첫 합성 실험 기록, 실험별 원문 보고서
├─ src/kamp/                        코드 (PACE 공통 모듈은 메인 패키지와 같은 파일)
└─ outputs/                         실행 결과 (위 2절의 폴더), logs/ 단계별 실행 기록
```

## 5. 재현성

| 확인 | 결과 |
|---|---|
| ① 비교 실험 재실행 (이 패키지를 새로 만들어 `RUN_PART1_comparisons.ipynb` 실행) | 개발 저장소 결과 108개 파일과 대조: 104개 바이트 동일, 3개(공분산 축소 실험 표)는 부동소수점 마지막 자리만 다름(최대 4×10⁻¹² 수준, 판정·경보 수 동일 — 이름을 바꾸지 않은 원래 코드도 같은 환경에서 같은 값), 1개는 실행 시각 기록 |
| ② 합성 이상 학습 신경망 | `outputs/sec2_synthetic_nn_train/`·`sec2_synthetic_nn_read/`는 개발 저장소 실행 결과를 이름만 바꿔 담은 것(이 패키지에서 다시 학습하지 않음, 약 30분). 그 실행은 원래 등록 실행과 허용오차(rtol 1e-6) 안에서 일치: 학습 56/56, 판독 16/16 파일(`records/synthetic_nn_*reference_check.json`) |
| 보고서 수치 대조 | 58/58 일치 (`outputs/report_numbers_supplementary.csv`) |
| 독립 재계산 | 프로젝트 코드 없이 다시 구현한 운영점 재계산 22/22, 적응형 기준·시점 결합 판정 재계산 일치 |

이름 바꾸기와 대조는 개발 저장소의 `g6/5_작업도구/build_supplement.py`(고정 치환표, 분석 로직 수정 없음)와 `verify_supplement.py`로 합니다.

## 6. 해석 범위

- 이상 기록은 1개(21개 사이클)이고 개발 중 여러 차례 참조되었으므로, 실제 이상 기록에 대한 수치는 회고적 비교입니다(보고서 1.7절).
- 합성(주입) 변화의 결과는 생성 규칙에 조건부입니다. 실제 고장 유형과 다를 수 있습니다.
- 개선 후보들은 실험 전에 고정한 판정 기준(`preregistration/`)으로 판정했고, 모두 기준에 못 미쳐 PACE를 유지했습니다.
- LfF·CAPMix·IMPACT는 공개 코드의 핵심 연산을 이 과제의 15특징·작은 신경망에 적용한 것이며, 원 논문 구조 전체의 재현이 아닙니다.
