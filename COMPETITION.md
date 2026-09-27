# COMPETITION CONTRACT — Highest Authority In This Repository

This file outranks every other file, agent, skill, hypothesis, and past decision. Nothing in the project may waive a row below. Claude must not edit this file (it is write-protected in `.claude/settings.json`); only the team edits it, e.g. when the full official notice becomes available.

## 1. Official Written-Evaluation Rubric (verbatim, authoritative)

The Korean text below is the official wording supplied by the team. It is kept verbatim on purpose so that translation cannot drift. The English translation follows; if the two ever disagree, the Korean text wins.

```text
<서면평가 지표 및 내용>
1. 데이터 이해 및 진단 (배점: 15)
   데이터의 생산단위, 변수 의미, 시간·설비·제품 간 관계, 결측·중복·이상치·불균형을 분석하고 전처리 및 검증전략을 제시
2. AI 예측모델 개발 (배점: 40)
   제조 이상 확률을 예측하는 모델을 개발하시오. 베이스라인을 포함하여 2개 이상의 모델을 비교(F1-score 등)하고 최종모델의 선정근거 설명
3. 영향요인 및 오류분석 (배점: 15)
   주요 영향변수와 변수 간 상호작용을 분석하고, False Negative와 False Positive가 집중되는 공정조건을 도출
4. 현장 활용방안 (배점: 10)
   예측결과를 사전경보, 품질검사 우선순위, 공정점검 또는 작업자 의사결정에 활용하는 방안 제안
5. 창의성·차별성 (배점: 10)
   불균형 학습, 앙상블, 불확실성 추정, 확률보정, 제조지식 결합 등 차별화된 방법 제안
6. 코드 및 재현성 (배점: 10)
   동일 환경에서 데이터 전처리부터 학습·추론·결과생성까지 자동 실행
합계 (배점: 100)
```

## 2. English Translation And What Each Row Obliges Us To Deliver

| # | Official requirement (translation) | Points | Deliverable that proves it (evidence must exist in the repo) |
|---|---|---:|---|
| R1 | Analyze the data's production unit, variable meaning, time–equipment–product relationships, missing values, duplicates, outliers, and imbalance; present a preprocessing and validation strategy. | 15 | Data contract (`rules/DATA.md` §D9 output): unit table, variable meaning, time/burst structure, missing/duplicate/outlier/imbalance counts with denominators, split manifest, validation strategy. |
| R2 | **Develop a model that predicts the probability of a manufacturing anomaly.** Compare **two or more models including a baseline** (F1-score etc.) and explain the rationale for selecting the final model. | **40** | (a) every compared model outputs a defined anomaly probability (`rules/EVALUATION.md` §E5); (b) ≥2 models incl. a baseline, same protocol; (c) F1 with TP/FP/FN and unit; (d) written selection rationale including early detection and false alarms. |
| R3 | Analyze key influencing variables and interactions among variables; **derive the process conditions where False Negatives and False Positives concentrate.** | 15 | Influence/interaction analysis of the final model; FN and FP concentration by condition slice with exposure denominators (`rules/EVALUATION.md` §E7, §E11). |
| R4 | Propose how prediction results support **pre-alarms, quality-inspection priority, process checks, or operator decisions.** | 10 | Alarm levels, actions, recheck logic tied to measured latency and false-alarm rates. |
| R5 | Propose a differentiated method, **e.g. imbalance learning, ensembles, uncertainty estimation, probability calibration, manufacturing-knowledge integration.** | 10 | One (or a few) differentiated mechanisms mapped to these named categories, with OFF/ON ablation (`rules/CREATIVITY.md` §K6). The list is examples ("등"), not exhaustive. |
| R6 | **Automatically execute** everything from data preprocessing through training, inference, and result generation **in the same environment.** | 10 | One entry notebook that runs top-to-bottom (Run All) and regenerates predictions, tables, and figures; environment file; seeds; configs. |
| | **Total** | **100** | |

Reading notes that bind the project:
- R2 literally asks for a **probability**. An anomaly score is not enough; a probability layer with a stated target and calibration check is mandatory, and its limits must be written down.
- R2 weighs 40 of 100 points. Work order, report order, and time allocation follow the rubric order. R2 is secured before optional creative work.
- R3 asks for **process conditions**. The data has no explicit process variables, so conditions must be derived from observable proxies (e.g. amplitude/current level regime, burst length, position in recording) and labelled as proxies.
- R5's named categories are the judges' vocabulary. A differentiation claim must say which category it belongs to.

## 3. Task Statement (team summary — replace with the official wording if available)

Using **upper vibration, lower vibration, and current time series of the press hydraulic-pump motor**, detect equipment anomalies **as early as possible**, while **reducing false alarms caused by normal operating changes**, and **analyze the conditions that produce missed detections and false alarms**.

Consequences: detection delay and normal-operation false alarms are first-class metrics next to F1. A model with better F1 but later detection or more normal-change alarms may be inferior.

## 4. Development Environment And Submission (team-supplied excerpt)

- Language/environment: **Python**, **Anaconda + Jupyter Notebook**.
- Source-code ZIP must contain: **source code**, **`requirements.txt` or `environment.yml`**, **training data**, **README**, and a **prediction-result file for the test data**.
- If the full official notice specifies other names, schemas, or packaging, the notice wins; the team updates this file.

## 5. Compliance Checklist (copied into every gate package)

Status values: `MET / OPEN / BLOCKED / NOT YET DUE`. `OPEN` is never silently treated as `MET`. A final submission cannot pass with any row `OPEN` or `BLOCKED`.

| ID | Requirement | Status | Evidence path |
|---|---|---|---|
| R1 | Data understanding & validation strategy | | |
| R2a | Anomaly-probability model with defined target and calibration check | | |
| R2b | ≥2 models incl. baseline, same protocol, F1 with counts/unit | | |
| R2c | Final-model selection rationale (F1 + delay + false alarms) | | |
| R3 | Influencing variables, interactions, FN/FP concentration conditions with exposure | | |
| R4 | Field use: pre-alarm / inspection priority / process check / operator decision | | |
| R5 | Differentiated method mapped to a named category, with ablation | | |
| R6 | Run-All notebook reproduces preprocessing → training → inference → results | | |
| T1 | Early detection and normal-change false alarms reported | | |
| Z1 | Submission ZIP: code, env file, training data, README, test prediction file | | |
