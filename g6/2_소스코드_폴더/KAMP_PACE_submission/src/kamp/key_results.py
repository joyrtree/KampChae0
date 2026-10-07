# 역할: 보고서 핵심 표 정리, 테스트 예측 파일 배치
"""Collect the headline numbers of the report into a few readable tables.

Reads only files the earlier pipeline steps wrote; fits nothing. Writes UTF-8 (with BOM,
so Excel opens Korean labels correctly) CSV files to results/key_results/ and copies the
test prediction file to the package root.

Tables
  1_model_comparison.csv        PACE vs 5 baseline models, decision at 0.3 s, both alarm budgets
  2_detection_by_decision_time.csv  detection and false alarms when deciding at 0.1 / 0.2 / 0.3 s
  3_within_day_false_alarms.csv normal-operation-change control (same day, fit early / judge late and reverse)
  4_sensor_removal.csv          one channel removed, refit and re-evaluated
  5_feature_importance.csv      permutation importance of PACE's 15 features
  6_module_ablation.csv         PACE with each module switched off
  7_test_prediction_summary.csv what test_predictions.csv contains, per alarm budget
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from kamp.data_audit import ROOT

TABLES = ROOT / "outputs" / "tables"
ABLATION = ROOT / "outputs" / "ablation"
OUT = ROOT / "outputs" / "key_results"

MODEL_NAMES = {
    "B": "PACE (제안 모델)",
    "A": "기본1 진동 RMS 규칙",
    "TS": "기본2 채널별 z점수",
    "B2_IF": "기본3 Isolation Forest",
    "LR": "기본4 로지스틱 회귀(지도학습)",
    "GB": "기본5 그래디언트 부스팅(지도학습)",
}
MODEL_ORDER = list(MODEL_NAMES)
BUDGET_NAMES = {"1/120": "엄격 (1/120)", "6/120": "주의 (6/120)"}
RULE = "amended_rank_descent"
DECISION_SECONDS = {2: 0.1, 3: 0.2, 4: 0.3}
CHANNEL_NAMES = {"AI0_Vibration": "진동 AI0", "AI1_Vibration": "진동 AI1",
                 "AI2_Current": "전류 AI2", "none (reference)": "없음 (3채널 모두 사용)"}
STAT_NAMES = {"mean": "평균", "sd": "표준편차", "min": "최소", "max": "최대",
              "mad1": "평균 절대 차분"}
ABLATION_NAMES = {
    "PACE-FULL": "PACE (모듈 전체 사용)",
    "PLAIN-MD": "맨 마할라노비스 (모듈 4개 모두 끔)",
    "ABL-RAW": "모듈1 끔: 정밀도 통일 없음",
    "ABL-WHOLE": "모듈2 끔: 사이클 끝까지 보고 1회 판정",
    "ABL-N4ONLY": "모듈3 끔: 0.3초 1회 판정",
    "ABL-INDEP": "모듈3 끔: 시점마다 예산 따로",
    "ABL-SHAREDQ": "모듈3 규칙 끔: 공통 분위수 임계값",
    "ABL-CHI2": "모듈4 끔: Platt 대신 카이제곱 확률",
    "ABL-INV": "핵심 점수: 의사역행렬 대신 일반 역행렬",
}


def _budget(s: str) -> str:
    return BUDGET_NAMES[s.split(" ")[0]]


def _first(x) -> float:
    return float(str(x).split("±")[0])


def model_comparison() -> pd.DataFrame:
    r2 = pd.read_csv(TABLES / "compare_r2_comparison_table.csv")
    r2 = r2[(r2.threshold_rule == RULE) & r2.detector.isin(MODEL_ORDER)]
    lat = pd.read_csv(TABLES / "compare_latency.csv")
    lat = lat[(lat.threshold_rule == RULE) & (lat.decision_n == 4) & lat.alarm]
    med = lat.groupby(["arm", "budget"]).first_alarm_seconds.median()
    rows = []
    for r in r2.itertuples():
        b = r.policy_budget.split(" ")[0]
        rows.append({
            "모델": MODEL_NAMES[r.detector],
            "오경보_예산": _budget(r.policy_budget),
            "이상_탐지(21개_중)": _first(r.TP_of_21),
            "정상_오경보(381판정_중)": _first(r.FP_of_381),
            "F1": round(_first(r.F1), 4),
            "Brier(확률오차)": round(float(r.brier_mean), 4),
            "첫경보_중앙값(초)": float(med.get((r.detector, b), float("nan"))),
            "난수_사용": "없음(결정적)" if "deterministic" in str(r.detector_seeds) else "시드 3개 평균",
        })
    out = pd.DataFrame(rows)
    out["_m"] = out["모델"].map({v: i for i, v in enumerate(MODEL_NAMES.values())})
    return out.sort_values(["오경보_예산", "_m"], ascending=[True, True]).drop(columns="_m")


def detection_by_decision_time() -> pd.DataFrame:
    sw = pd.read_csv(TABLES / "compare_sensitivity_sweep_n2_10.csv")
    sw = sw[(sw.threshold_rule == RULE) & sw.arm.isin(MODEL_ORDER) & sw.decision_n.isin(DECISION_SECONDS)]
    out = pd.DataFrame({
        "모델": sw.arm.map(MODEL_NAMES),
        "오경보_예산": sw.budget.map(_budget),
        "판정_시점(초)": sw.decision_n.map(DECISION_SECONDS),
        "이상_탐지(21개_중)": sw.TP_mean.round(2),
        "정상_오경보(381판정_중)": sw.FP_mean.round(2),
        "F1": sw.f1_mean.round(4),
    })
    out["_m"] = sw.arm.map({k: i for i, k in enumerate(MODEL_ORDER)})
    return out.sort_values(["오경보_예산", "판정_시점(초)", "_m"],
                           ascending=[True, True, True]).drop(columns="_m")


def within_day_false_alarms() -> pd.DataFrame:
    wd = pd.read_csv(TABLES / "robust_within_day_control.csv")
    wd = wd[wd.arm.isin(MODEL_ORDER)]
    g = wd.groupby(["arm", "direction", "nominal_budget"]).report_alarms.mean().reset_index()
    names = {"forward_fit_early_report_late": "정방향: 앞 시간(0-131) 학습 → 뒤 시간(176-351) 판정",
             "backward_fit_late_report_early": "역방향: 뒤 시간(220-351) 학습 → 앞 시간(0-175) 판정"}
    out = pd.DataFrame({"모델": g.arm.map(MODEL_NAMES), "대조_방향": g.direction.map(names),
                        "오경보_예산": g.nominal_budget.map(_budget),
                        "정상_오경보(176개_중)": g.report_alarms.round(1),
                        "오경보율(%)": (g.report_alarms / 176 * 100).round(2)})
    out["_m"] = g.arm.map({k: i for i, k in enumerate(MODEL_ORDER)})
    return out.sort_values(["대조_방향", "오경보_예산", "_m"],
                           ascending=[False, True, True]).drop(columns="_m")


def sensor_removal() -> pd.DataFrame:
    cr = pd.read_csv(TABLES / "robust_channel_removal_summary.csv")
    cr = cr[(cr.threshold_rule == RULE) & cr.arm.isin(MODEL_ORDER)]
    out = pd.DataFrame({"모델": cr.arm.map(MODEL_NAMES),
                        "제거한_채널": cr.removed_channel.map(CHANNEL_NAMES),
                        "오경보_예산": cr.budget.map(_budget),
                        "이상_탐지(21개_중)": cr.TP_mean.round(2),
                        "정상_오경보(381판정_중)": cr.FP_mean.round(2),
                        "F1": cr.f1_mean.round(4)})
    out["_m"] = cr.arm.map({k: i for i, k in enumerate(MODEL_ORDER)})
    return out.sort_values(["오경보_예산", "_m", "제거한_채널"],
                           ascending=[True, True, True]).drop(columns="_m")


def feature_importance() -> pd.DataFrame:
    pi = pd.read_csv(TABLES / "robust_permutation_importance.csv")
    pi = pi[pi.arm == "B"].sort_values("importance_mean", ascending=False)
    return pd.DataFrame({"특징": pi.feature, "채널": pi.channel.map(CHANNEL_NAMES),
                         "통계량": pi.statistic.map(STAT_NAMES),
                         "섞었을_때_AUROC_감소": pi.importance_mean.round(4)})


def module_ablation(ablation_dir: Path = ABLATION) -> pd.DataFrame:
    s = pd.read_csv(Path(ablation_dir) / "ablation_summary.csv")
    rows = []
    for r in s.itertuples():
        for b, sfx in (("엄격 (1/120)", "1"), ("주의 (6/120)", "6")):
            rows.append({"구성": ABLATION_NAMES.get(r.detector, r.detector),
                         "오경보_예산": b,
                         "이상_탐지(21개_중)": getattr(r, f"TP_{sfx}"),
                         "정상_오경보(381판정_중)": getattr(r, f"FP_{sfx}"),
                         "F1": getattr(r, f"F1_{sfx}"),
                         "첫경보_중앙값(초)": getattr(r, f"latency_median_s_{sfx}"),
                         "하루내_정방향_오경보(176중)": getattr(r, f"wd_fwd_{sfx}"),
                         "하루내_역방향_오경보(176중)": getattr(r, f"wd_bwd_{sfx}"),
                         "Brier(확률오차)": r.brier})
    return pd.DataFrame(rows)


def test_prediction_summary(pred: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for op, g in pred.groupby("operating_point", sort=True):
        ab = g[g.recording == "abnormal"]
        nm = g[g.recording == "normal"]
        first = ab[ab.alarm].first_alarm_seconds.value_counts().to_dict()
        rows.append({"오경보_예산": _budget(op), "행수": len(g),
                     "이상_경보(21개_중)": int(ab.alarm.sum()),
                     "정상_경보(381판정_중)": int(nm.alarm.sum()),
                     "첫경보_0.1초": int(first.get(0.1, 0)),
                     "첫경보_0.2초": int(first.get(0.2, 0)),
                     "첫경보_0.3초": int(first.get(0.3, 0)),
                     "확률_없는_행": int(g.predicted_probability.isna().sum()),
                     "판단보류_행": int(g.abstained.sum())})
    return pd.DataFrame(rows)


def main(ablation_dir: Path = ABLATION, copy_predictions_to: Path | None = ROOT) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    pred = pd.read_csv(TABLES / "test_predictions.csv")
    tables = {
        "1_model_comparison.csv": model_comparison(),
        "2_detection_by_decision_time.csv": detection_by_decision_time(),
        "3_within_day_false_alarms.csv": within_day_false_alarms(),
        "4_sensor_removal.csv": sensor_removal(),
        "5_feature_importance.csv": feature_importance(),
        "6_module_ablation.csv": module_ablation(ablation_dir),
        "7_test_prediction_summary.csv": test_prediction_summary(pred),
    }
    for name in tables:
        tables[name] = tables[name].reset_index(drop=True)
        tables[name].to_csv(OUT / name, index=False, encoding="utf-8-sig")
    if copy_predictions_to is not None:
        shutil.copyfile(TABLES / "test_predictions.csv", Path(copy_predictions_to) / "test_predictions.csv")
    return tables


if __name__ == "__main__":
    for k, v in main(copy_predictions_to=None).items():
        print(f"\n== {k}\n{v.to_string(index=False)}")
