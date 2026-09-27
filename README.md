# KAMP 소성가공 예지보전 AI

## 1. 프로젝트 소개

프레스 설비의 진동(AI0, AI1)과 전류(AI2) 센서 데이터로 설비 상태(`Equipment_state`: 0=정상, 1=이상)를 예측합니다.

## 2. 데이터셋

| 파일 | 행 수 | 기간 | 라벨 |
|---|---|---|---|
| `data/press_data_normal.csv` | 20,000 | 2022-07-12 00:00 ~ 01:16 | 0 (정상) |
| `data/outlier_data.csv` | 600 | 2022-07-17 10:51 ~ 10:53 | 1 (이상) |

- 100ms 간격으로 샘플링되며, 최대 50행 단위의 **구간(segment)** 으로 끊겨 수집됩니다 (정상 599구간, 이상 21구간).
- 결측치는 없습니다. 클래스 비율은 약 33:1로 불균형이 큽니다.
- 정상 상태에서 전류는 부드러운 사인파(±270)이고 진동은 ±0.35 이내입니다.
- 이상 상태에서는 진동이 ±1.8까지 튀고, 전류는 들쭉날쭉하며 기준선이 -400~+540 사이에서 흔들립니다.
- 다만 **이상 파일의 많은 행이 개별적으로는 정상처럼 보입니다.** 그래서 한 행만 보는 대신 1초 윈도우 특성을 사용합니다.

![signals](reports/figures/signal_examples.png)

## 3. 문제 정의

## 4. 프로젝트 구조

## 5. 환경 설치

```bash
pip install -r requirements.txt
```

## 6. 데이터 전처리

- **특성 (`src/features.py`)**: 센서별로 구간 안에서 과거 10행(1초)의 이동 평균, 표준편차, 절댓값 최대치, 1차 차분 표준편차(거칠기)를 계산하고, 진동 크기도 추가합니다. 과거와 현재 행만 사용하므로 실시간 적용이 가능합니다.

## 7. 학습 방법

- **모델 (`src/train.py`)**
  - 지도학습: RandomForest, HistGradientBoosting (`class_weight="balanced"`)
  - 비지도학습: IsolationForest. 정상 데이터만으로 학습하고, 정상 점수의 99.5% 분위수를 임계값으로 씁니다.

```bash
cd src
python train.py   # 교차검증 결과 → reports/, 최종 모델 → models/rf_window.joblib
```

## 8. 추론 방법

## 9. 평가 방법

- **검증**: 같은 구간의 행이 학습과 평가에 동시에 들어가 성능이 부풀려지지 않도록, `StratifiedGroupKFold`(5-fold)로 **구간 단위** 분할을 합니다.

## 10. 테스트 데이터 예측 방법

## 11. 결과

### 결과 (5-fold 교차검증, out-of-fold)

| 모델 | 특성 | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| **RandomForest** | **window** | **0.997** | **0.977** | **0.966** | **0.905** | **0.935** |
| HistGB | window | 0.990 | 0.959 | 0.911 | 0.917 | 0.914 |
| IsolationForest | window | 0.950 | 0.553 | 0.735 | 0.457 | 0.563 |
| RandomForest | raw | 0.886 | 0.540 | 0.517 | 0.533 | 0.525 |
| HistGB | raw | 0.886 | 0.542 | 0.212 | 0.685 | 0.324 |
| IsolationForest | raw | 0.784 | 0.299 | 0.597 | 0.232 | 0.334 |

- 윈도우 특성을 쓰면 PR-AUC가 0.54에서 0.98로 올라갑니다. 가장 중요한 특성은 **전류 거칠기**(`AI2_Current_rdiffstd`)입니다.
- 구간 단위로 보면 RandomForest는 이상 구간 21개를 모두 잡았습니다(recall 1.0). 다만 정상 구간 일부에서 오경보가 나 구간 precision은 0.60입니다. 필요하면 임계값을 조정할 수 있습니다.
- 한계: 이상 데이터가 약 3분, 21구간뿐이고 정상 데이터와 수집일이 다릅니다. 따라서 실제 성능은 다른 날짜의 이상 데이터로 다시 검증해야 합니다.

![comparison](reports/figures/model_comparison.png)
![importance](reports/figures/feature_importance.png)

## 12. 재현 방법

```bash
pip install -r requirements.txt
cd src
python train.py   # 교차검증 결과 → reports/, 최종 모델 → models/rf_window.joblib
python plots.py   # 그림 → reports/figures/
```
