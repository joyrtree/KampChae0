# 역할: 보고서 수치 대조표: 보충 실험에 근거한 보고서 수치를 결과 파일에서 다시 읽어 일치 여부를 기록
"""Report numbers that rest on the supplementary experiments, recomputed from their output files.

One row per number quoted in the final report (sections 1-6) whose evidence is NOT produced by the
main submission notebook: report location, the statement, the value printed in the report, the
value read back from the output file, whether the two agree at the report's rounding, and the file.
Reads output files only; fits nothing.

    PYTHONPATH=src python -m kamp.report_numbers_supplementary
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "report_numbers_supplementary.csv"
rows: list[dict] = []


def csv(rel: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / rel)


def add(where: str, item: str, reported: str, computed: str, ok: bool, source: str) -> None:
    rows.append(dict(report_location=where, item=item, reported=reported, computed=computed,
                     agrees=bool(ok), source=source))


def channel_relations() -> None:
    f = "outputs/sec1_channel_relations/channel_relations.csv"
    r = csv(f).set_index(["claim", "recording"]).value
    spec = r[("AI2_Current mean spectrum, 50-sample bursts", "normal")]
    share = float(spec.split("0.6 Hz=")[1].split("%")[0])
    add("1.1절 표 1-2", "전류 0.6 Hz 주기 성분의 대역 전력 비중", "65%", f"{share}%", round(share) == 65, f)
    slope = {rec: float(r[("log(RMS AI0) vs log(RMS AI2) burst-level slope", rec)].split("slope=")[1].split(",")[0])
             for rec in ("normal", "abnormal")}
    add("1.5절", "사이클 RMS 로그-로그 기울기 정상 / 이상", "0.687 / -0.303",
        f"{slope['normal']} / {slope['abnormal']}", (slope["normal"], slope["abnormal"]) == (0.687, -0.303), f)
    corr = {rec: float(r[("sample-level channel correlation", rec)].split("AI0-AI1=")[1].split()[0])
            for rec in ("normal", "abnormal")}
    add("1.5절", "두 진동 채널 상관 정상 → 이상", "+0.368 → -0.381", f"{corr['normal']} → {corr['abnormal']}",
        (corr["normal"], corr["abnormal"]) == (0.368, -0.381), f)


def time_axis() -> None:
    d = "outputs/sec1_time_axis_check/"
    sp = csv(d + "sample_spacing_and_gap_rule.csv").set_index("recording")
    add("1.2절", "버스트 안 0.1초 간격 수 정상 / 이상 (전부 0.1초)", "19,400 / 579",
        f"{sp.loc['normal', 'intervals_exactly_0_1s']:,} / {sp.loc['abnormal', 'intervals_exactly_0_1s']}",
        (sp.intervals_exactly_0_1s == sp.intervals_inside_bursts).all()
        and (sp.loc["normal", "intervals_exactly_0_1s"], sp.loc["abnormal", "intervals_exactly_0_1s"]) == (19400, 579),
        d + "sample_spacing_and_gap_rule.csv")
    add("1.2절", "0.1초와 1.5초 사이 간격", "0", str(int(sp.intervals_between_0_1_and_1_5s.sum())),
        sp.intervals_between_0_1_and_1_5s.sum() == 0, d + "sample_spacing_and_gap_rule.csv")
    add("1.2절", "분할 기준 0.11-1.54초에서 사이클 수", "정상 599 · 이상 21 (기준값에 무관)",
        f"{sp.loc['normal', 'bursts_at_0_2s_rule']} · {sp.loc['abnormal', 'bursts_at_0_2s_rule']}; "
        f"{sp.loc['normal', 'gap_rules_with_same_burst_count']}",
        sp.gap_rules_with_same_burst_count.str.startswith("0.11-1.54 s (144/144)").all(),
        d + "sample_spacing_and_gap_rule.csv")
    cs = csv(d + "cycle_structure_summary.csv").set_index("recording")
    n, a = cs.loc["normal"], cs.loc["abnormal"]
    add("1.2절", "시작 간격 중앙값 정상 (이상)", "7.96초 (8.13초)",
        f"{n.start_interval_median_s:.2f}초 ({a.start_interval_median_s:.2f}초)",
        (round(n.start_interval_median_s, 2), round(a.start_interval_median_s, 2)) == (7.96, 8.13),
        d + "cycle_structure_summary.csv")
    add("1.2절, 표 1-3", "50샘플 상한에서 잘린 버스트", "정상 202/599 · 이상 5/21",
        f"{n.bursts_at_50_sample_cap}/{n.bursts} · {a.bursts_at_50_sample_cap}/{a.bursts}",
        (n.bursts_at_50_sample_cap, a.bursts_at_50_sample_cap) == (202, 5), d + "cycle_structure_summary.csv")
    add("1.2절, 표 1-3", "정상 기록 시간 중 데이터가 없는 비율", "약 57%", f"{n.share_of_time_without_data:.1%}",
        round(n.share_of_time_without_data, 2) == 0.57, d + "cycle_structure_summary.csv")
    add("1.2절, 표 1-3", "사이클 누락 추정 (시작 간격 약 두 주기)", "7곳 (13.3-17.6초)",
        f"{n.missing_cycles}곳 ({n.missing_cycle_start_gap_s}초)",
        (n.missing_cycles, n.missing_cycle_start_gap_s) == (7, "13.3-17.6"), d + "cycle_structure_summary.csv")
    add("1.2절, 표 1-3", "기록이 멈췄다가 다시 시작된 곳", "27곳 (1-22샘플에서 멈춤, 1.5-3.8초 뒤 재시작)",
        f"{n.restarts_inside_a_cycle}곳 ({n.stopped_after_samples}샘플, {n.restart_after_s}초)",
        (n.restarts_inside_a_cycle, n.stopped_after_samples, n.restart_after_s) == (27, "1-22", "1.5-3.8"),
        d + "cycle_structure_summary.csv")
    add("1.2절, 표 1-3", "그중 1-3샘플 조각", "14개", f"{n.front_fragments_1_3_samples}개",
        n.front_fragments_1_3_samples == 14, d + "cycle_structure_summary.csv")
    add("1.2절", "1버스트 = 1사이클이 성립하는 정상 버스트", "545/599 (약 91%)",
        f"{n.one_burst_one_cycle} ({n.one_burst_one_cycle_share:.0%})", n.one_burst_one_cycle == "545/599",
        d + "cycle_structure_summary.csv")
    add("1.2절", "이상 기록 시작 간격 범위 (불규칙 없음)", "6.68-9.86초",
        f"{a.start_interval_min_s:.2f}-{a.start_interval_max_s:.2f}초, 누락 {a.missing_cycles}·끊김 {a.restarts_inside_a_cycle}",
        (round(a.start_interval_min_s, 2), round(a.start_interval_max_s, 2), a.missing_cycles,
         a.restarts_inside_a_cycle) == (6.68, 9.86, 0, 0), d + "cycle_structure_summary.csv")
    sb = csv(d + "short_bursts.csv").set_index("n_samples")
    add("표 1-3", "짧은 사이클 1·2·3샘플 (정상 중 나뉜 사이클 앞 조각)", "9·7·9개 (14개)",
        f"{'·'.join(str(sb.loc[k, 'bursts']) for k in (1, 2, 3))}개 ({sb.normal_split_front_fragments.sum()}개)",
        tuple(sb.bursts) == (9, 7, 9) and sb.normal_split_front_fragments.sum() == 14, d + "short_bursts.csv")
    ef = pd.read_csv(ROOT / (d + "irregular_bursts_scores_and_alarms.csv"), dtype={"value": str})
    v = {(r.view.split(",")[0] + r.view.split("budget")[-1] if "budget" in r.view else r.view.split(",")[0], r.group):
         (r.bursts, r.value) for r in ef.itertuples()}
    tb, tr = v[("train 0-351", "split_back")], v[("train 0-351", "regular")]
    add("1.2절", "학습 구간 0.3초 점수 중앙값: 나뉜 뒤 버스트 vs 일반", "11.97 vs 12.52", f"{tb[1]} vs {tr[1]}",
        (tb[1], tr[1]) == ("11.97", "12.52"), d + "irregular_bursts_scores_and_alarms.csv")
    for budget, tier, want in (("1/120", "엄격", "1/11 vs 7/154"), ("6/120", "주의", "1/11 vs 21/154")):
        b = v[("same-day forward control (report 176-351) " + budget, "split_back")]
        r = v[("same-day forward control (report 176-351) " + budget, "regular")]
        got = f"{b[1]}/{b[0]} vs {r[1]}/{r[0]}"
        add("1.2절", f"같은 날 정방향 {tier} 경보: 나뉜 뒤 버스트 vs 일반", want, got, got == want,
            d + "irregular_bursts_scores_and_alarms.csv")
    val = [x for k, x in v.items() if k[0].startswith("validation")]
    add("1.2절", "검증 구간 불규칙 버스트의 경보 (두 예산)", "9개 모두 경보 없음",
        "; ".join(f"{x[1]}/{x[0]}" for x in val), all(x[1] == "0" and x[0] == 9 for x in val),
        d + "irregular_bursts_scores_and_alarms.csv")


def synthetic_networks() -> None:
    names = {"SYN-OCE": "합성 기본 신경망", "SYN-OVCE": "+ 관측 가시성", "SYN-OLFF": "난이도 재가중 신경망 (LfF)",
             "SYN-HOFF": "출력층 재학습", "SYN-HCAP": "+ 정상-합성 혼합 (CAPMix)", "SYN-HFAIL": "+ 난이도 가중",
             "SYN-HINF": "+ 영향 가중 (IMPACT)", "SYN-HSEQ": "+ 난이도·영향 결합", "SYN-HSHUFF": "가중 무작위 대조",
             "SYN-HMORE": "+ 실제 정상 추가", "B-G3": "PACE (정상 0-351)", "B-MATCHED": "PACE (정상 0-219)"}
    report = {"B-G3": ("0.993", None, "18 (0)", "18 (0)"), "B-MATCHED": ("0.992", None, "17 (0)", "18 (0)"),
              "SYN-OCE": ("0.936", "0.902-0.978", "16.0 (0.33)", "17.0 (0.67)"),
              "SYN-OVCE": ("0.936", "0.902-0.978", "15.0 (0.67)", "16.7 (1.00)"),
              "SYN-OLFF": ("0.519", "0.362-0.672", "4.3 (1.67)", "6.0 (9.33)"),
              "SYN-HOFF": ("0.937", "0.897-0.977", "14.7 (0.67)", "16.7 (0.67)"),
              "SYN-HCAP": ("0.945", "0.914-0.975", "15.3 (0.67)", "17.0 (0.67)"),
              "SYN-HFAIL": ("0.939", "0.904-0.978", "15.3 (0.67)", "17.0 (1.00)"),
              "SYN-HINF": ("0.948", "0.909-0.977", "16.3 (0.67)", "18.0 (0.67)"),
              "SYN-HSEQ": ("0.948", "0.906-0.976", "16.0 (0.67)", "17.7 (1.67)"),
              "SYN-HSHUFF": ("0.945", "0.914-0.978", "15.0 (0.67)", "17.3 (0.67)"),
              "SYN-HMORE": ("0.953", "0.919-0.978", "16.0 (0.33)", "17.7 (1.33)")}
    tf = csv("outputs/sec2_synthetic_nn_read/analysis/threshold_free.csv")
    tf = tf[tf.prefix.eq(4)].assign(mode=lambda t: t.detector.str.rsplit(".s", n=1).str[0])
    au = tf.groupby("mode").AUROC.agg(["mean", "min", "max"])
    # TP over 21 abnormal bursts, FP over the 127 normal test bursts (per seed, then seed mean)
    rh = csv("outputs/sec2_synthetic_nn_read/analysis/retrospective_headline.csv")
    rh = rh.assign(mode=rh.detector.str.rsplit(".s", n=1).str[0])
    for mode, (auc, rng, strict, caution) in report.items():
        got_auc = f"{au.loc[mode, 'mean']:.3f}"
        got_rng = f"{au.loc[mode, 'min']:.3f}-{au.loc[mode, 'max']:.3f}"
        cells = []
        for b in ("1/120", "6/120"):
            q = rh[rh["mode"].eq(mode) & rh.budget.eq(b)]
            tp, fp = q.TP.mean(), q.FP.mean()
            cells.append(f"{tp:.0f} ({fp:.0f})" if mode.startswith("B-") else f"{tp:.1f} ({fp:.2f})")
        got = f"AUROC {got_auc}" + (f" ({got_rng})" if rng else "") + f"; 엄격 {cells[0]}; 주의 {cells[1]}"
        want = f"AUROC {auc}" + (f" ({rng})" if rng else "") + f"; 엄격 {strict}; 주의 {caution}"
        add("2.7절 표 2-6", names[mode], want, got, got == want, "outputs/sec2_synthetic_nn_read/analysis/threshold_free.csv, retrospective_headline.csv")
    loss = csv("outputs/sec2_synthetic_nn_train/sequential/normal_loss_priority_summary.csv")
    loss = loss[loss.prefix.eq(4) & loss.budget.eq(1)].set_index(["scope", "mode"])
    got = " / ".join(f"{loss.loc[('primary', m), 'normal_BCE_mean']:.3f}" for m in ("SYN-HMORE", "SYN-HSEQ", "SYN-HCAP"))
    add("2.7절 단계 ⑤", "개발용 실제 정상 손실: 실제 정상 추가 / 결합 가중 / 혼합만", "0.473 / 0.487 / 0.528", got,
        got == "0.473 / 0.487 / 0.528", "outputs/sec2_synthetic_nn_train/sequential/normal_loss_priority_summary.csv")
    got = "; ".join(f"{s} {loss.loc[(s, 'SYN-HSEQ'), 'alarms_mean']:.2f} vs {loss.loc[(s, 'SYN-HCAP'), 'alarms_mean']:.2f}"
                    for s in ("primary", "forward", "reverse"))
    add("2.7절 판정", "엄격 예산 정상 경보 결합 가중 vs 혼합만 (개발 66 · 정방향 176 · 역방향 176)",
        "3.67 vs 3.67; 21.3 vs 20.0; 16.3 vs 18.3", got,
        got == "primary 3.67 vs 3.67; forward 21.33 vs 20.00; reverse 16.33 vs 18.33",
        "outputs/sec2_synthetic_nn_train/sequential/normal_loss_priority_summary.csv")
    lk = csv("outputs/sec2_synthetic_nn_read/analysis/locked_headline.csv")
    lk = lk[lk.budget.eq("6/120")].set_index(["mode", "cell", "severity"]).alarm_rate_seed_mean
    cur = "P01 current shift onset1"
    got = f"{lk[('SYN-HCAP', cur, 2.0)]:.0%} vs {lk[('B-MATCHED', cur, 2.0)]:.0%}"
    add("2.7절, 3.5절", "주입 전류 변화 강도 2 (주의): 혼합 구성 vs PACE(0-219)", "71% vs 32%", got,
        got == "71% vs 32%", "outputs/sec2_synthetic_nn_read/analysis/locked_headline.csv")
    report33 = {"P01 current shift onset1": "0.09 0.09 0.11 0.32", "P02 vibration-1 shift onset1": "0.10 0.10 0.11 0.12",
                "P04 held-family AI0 sample3": "0.10 0.09 0.09 0.11"}
    for cell, want in report33.items():
        got = " ".join(f"{lk[('B-MATCHED', cell, s)]:.2f}" for s in (0.25, 0.5, 1.0, 2.0))
        add("3.5절 표 3-3", f"주입 변화 탐지율 강도 0.25/0.5/1/2 — {cell}", want, got, got == want,
            "outputs/sec2_synthetic_nn_read/analysis/locked_headline.csv")
    p03 = lk[("B-MATCHED", "P03 gain corruption (assumed normal)", 0.02)]
    base = lk[("B-MATCHED", "locked actual normals", 0.0)]
    got = f"{round(p03 * 59)}/59 vs {round(base * 60)}/60"
    add("3.5절 표 3-3", "센서 이득 +2% 경보 vs 주입 없는 정상", "6/59 vs 6/60", got, got == "6/59 vs 6/60",
        "outputs/sec2_synthetic_nn_read/analysis/locked_headline.csv")
    sl = csv("outputs/sec2_synthetic_nn_read/analysis/condition_slices.csv")
    sl = sl[sl.detector.eq("B-G3.s0") & sl.budget.eq("1/120") & sl.variable.eq("length_bin")
            & sl.outcome.eq("missed_abnormal")].set_index("value")
    got = f"{sl.loc['20-39', 'events']}/{sl.loc['20-39', 'exposure']} vs {sl.loc['20-39', 'events_outside']}/{sl.loc['20-39', 'exposure_outside']}"
    add("3.6절 표 3-4", "미탐: 길이 20-39샘플 사이클 vs 나머지", "3/5 vs 0/16", got, got == "3/5 vs 0/16",
        "outputs/sec2_synthetic_nn_read/analysis/condition_slices.csv")


def first_study() -> None:
    f = "records/synthetic_nn_first_study/training_history.csv"
    h = csv(f)
    h = h[h.detector.eq("SYN-LFF") & h.prefix.eq(4)]
    last = h[h.epoch.eq(h.groupby("seed").epoch.transform("max"))]
    got = (f"정상 {last.negative_weight_mass.min():.0f}-{last.negative_weight_mass.max():.0f}, "
           f"합성 {last.positive_weight_mass.min():.0f}-{last.positive_weight_mass.max():.0f}, "
           f"정상 출력 {last.normal_mean_probability.min():.2f}-{last.normal_mean_probability.max():.2f}")
    ok = (790 <= last.negative_weight_mass.min() and last.negative_weight_mass.max() <= 930
          and 3600 <= last.positive_weight_mass.min() and last.positive_weight_mass.max() <= 3800
          and round(last.normal_mean_probability.min(), 2) >= 0.76 and round(last.normal_mean_probability.max(), 2) <= 0.81)
    add("2.7절 단계 ② (첫 실험 기록)", "직접 구현 LfF 마지막 회차 가중 합과 정상 출력 (0.3초)",
        "정상 약 800-920, 합성 약 3,700, 정상 출력 0.77-0.81", got, ok, f)


def candidates() -> None:
    f = "outputs/sec2_channel_union_ensemble/dx1_within_day_forward.csv"
    wd = csv(f).set_index("nominal_budget")
    pb = csv("outputs/sec2_channel_union_ensemble/dx1_union_vs_B_per_burst.csv")
    earlier = pb[pb.budget.eq("1/120") & pb.earlier].abnormal_burst.tolist()
    got = f"{len(earlier)}개 앞당김 {earlier}; 정방향 엄격 {wd.loc['1/120', 'B_alarms']} → {wd.loc['1/120', 'union_alarms']}/176"
    add("2.8절 표 2-7a 앙상블", "채널별 합집합: 더 이른 경보, 운전변화 경보", "3개 0.1초 앞당김, 8 → 26/176", got,
        len(earlier) == 3 and (wd.loc["1/120", "B_alarms"], wd.loc["1/120", "union_alarms"]) == (8, 26), f)
    f = "outputs/sec2_load_mode_feature_variants/premise_I1_chain_rule_forward_alarms.csv"
    pr = csv(f)
    hi = pr[pr.high_current]
    got = f"고전류 {len(hi)}/{len(pr)}건, 부하 축 기여 중앙값 {hi.share.median():.3f}"
    add("2.8절 표 2-7a, 3.3절", "같은 날 정방향 주의 경보 중 고전류, 부하 축 기여 중앙값", "22건 중 17건, 0.23", got,
        (len(hi), len(pr), round(hi.share.median(), 2)) == (17, 22, 0.23), f)
    f = "outputs/sec2_load_mode_feature_variants/full_reads.csv"
    fr = csv(f)
    loss = (fr.TP_non_target_B - fr.TP_non_target_cand)
    bwd_up = [r.candidate + " " + r.budget for r in fr.itertuples()
              if int(r.bwd_cand.split("/")[0]) > int(r.bwd_B.split("/")[0])]
    got = f"탐지 감소 0-{loss.max()}개 (최대: {fr.candidate[loss.idxmax()]}); 역방향 경보 증가: {', '.join(bwd_up)}"
    add("2.8절 표 2-7a 특징 보강", "특징 보강 후보 판독 (비대상 18개 중 탐지, 같은 날 역방향 경보)",
        "탐지 동일 또는 감소(최대 5개), 역방향 운전변화 경보 증가", got, loss.min() == 0 and loss.max() == 5 and len(bwd_up) > 0, f)
    v = json.loads((ROOT / "outputs/sec2_covariance_shrinkage/verdict.json").read_text())
    got = (f"상실 {v['C1_detail']['1/120']['lost']}; 정방향 주의 {v['C2_detail_LW_vs_B']['forward@6'][1]} → "
           f"{v['C2_detail_LW_vs_B']['forward@6'][0]}/176; 판정 {v['verdict']}")
    add("2.8절 표 2-7a 공분산", "축소 추정(Ledoit-Wolf): 실제 이상, 운전변화 경보", "20번 사이클 상실, 22 → 33/176", got,
        v["C1_detail"]["1/120"]["lost"] == [20] and v["C2_detail_LW_vs_B"]["forward@6"] == [33, 22],
        "outputs/sec2_covariance_shrinkage/verdict.json")
    f = "outputs/sec2_covariance_shrinkage/diagnostic_training_amount.csv"
    ta = csv(f)
    ta = ta[ta.arm.eq("B") & ta.budget.eq("1/120")].set_index("fit_set").non_target_TP_of_18
    got = f"0-351 전체 {ta['full 0-351']}/18, 하나 걸러 {ta['thinned even 0-351']}/18, 앞쪽 0-175 {ta['shortened 0-175']}/18"
    add("4.7절", "학습 정상 176개: 0-351 하나 걸러 vs 앞쪽 0-175 (엄격, 비대상 18개 중)", "하나 걸러 탐지 유지, 앞쪽만 1개 놓침",
        got, (ta["full 0-351"], ta["thinned even 0-351"], ta["shortened 0-175"]) == (18, 18, 17), f)
    f = "outputs/sec2_operating_point_audit/run1/A5_dominance.csv"
    a5 = csv(f).drop_duplicates("budget").set_index("budget")
    got = (f"엄격 {a5.loc['1/120', 'dominated_vectors_searched']:,} · 주의 {a5.loc['6/120', 'dominated_vectors_searched']:,}개 "
           f"확인, 더 낮출 수 있는 조합 {a5.dominated_admissible_found.sum()}; 낮출 수 없는 조합 엄격 "
           f"{a5.loc['1/120', 'supp_coordinatewise_maximal_admissible_vectors']} · 주의 "
           f"{a5.loc['6/120', 'supp_coordinatewise_maximal_admissible_vectors']}")
    add("2.2·2.8절", "임계값 조합 전수 확인 (예산별)", "약 150만 개, 더 낮출 조합 없음; 엄격 3개 · 주의 20개", got,
        a5.dominated_vectors_searched.between(1.4e6, 1.6e6).all() and a5.dominated_admissible_found.sum() == 0
        and (a5.loc["1/120", "supp_coordinatewise_maximal_admissible_vectors"],
             a5.loc["6/120", "supp_coordinatewise_maximal_admissible_vectors"]) == (3, 20), f)
    f = "outputs/sec2_operating_point_audit/run1/A8_integer_budget.csv"
    a8 = csv(f)
    got = "; ".join(f"{r.direction} {r.nominal_budget} → {r.achieved_threshold_block_alarms}/{r.threshold_block_bursts}"
                    for r in a8.itertuples())
    add("3.3절", "같은 날 대조 임계값 구간에서 맞춘 경보", "엄격 0/44 · 주의 2/44", got,
        sorted(set(zip(a8.nominal_budget, a8.achieved_threshold_block_alarms))) == [("1/120", 0), ("6/120", 2)], f)
    f = "outputs/sec2_adaptive_center_tracking/run1/normal_false_alarms.csv"
    nf = csv(f).set_index(["arm", "context", "budget"]).evaluation_alarms
    v20 = json.loads((ROOT / "outputs/sec2_adaptive_center_tracking/run1/verdict.json").read_text())
    crit = csv("outputs/sec2_adaptive_center_tracking/run1/criteria.csv").set_index("criterion").status
    c5 = crit.loc["5"] if "5" in crit.index else crit.loc[5]
    got = (f"정방향 엄격 {nf[('B', 'forward', '1/120')]} → {nf[('B-TRACK', 'forward', '1/120')]}/176; "
           f"기준 5(지속 이상 탐지 손실 ≤ 2pp) {c5}; 판정 {v20['outcome']}")
    add("2.8절 표 2-7a 적응형 기준", "정상 중심 실시간 추적: 운전변화 경보, 주입 지속 이상", "8 → 8, 지속 이상까지 따라가 탐지 손실",
        got, (nf[("B", "forward", "1/120")], nf[("B-TRACK", "forward", "1/120")], c5, v20["outcome"]) == (8, 8, "FAIL", "KILL"),
        f + ", criteria.csv, verdict.json")
    f = "outputs/sec2_adaptive_center_tracking/run1/mean_shift_EOF.csv"
    ms = csv(f)
    fw = ms[ms.direction.eq("forward")].ratio
    got = f"{fw.min():.0%}-{fw.max():.0%}"
    add("3.3절", "정방향 운전변화에서 평균 수준 이동이 설명하는 몫", "7-17%", got, got == "7%-17%", f)
    f = "outputs/sec2_sequential_score_accumulation/run1/single_shot_rates.csv"
    ss = csv(f)
    ss = ss[ss.decision_cell & ss.direction.eq("forward") & ss.budget.eq("1/120") & ss.card_id.ne("SC-P03")]  # P03 = gain change treated as normal
    tp = ss.groupby("arm").TP.sum()
    inj = ss.groupby("arm").injections.sum()
    rp = csv("outputs/sec2_sequential_score_accumulation/run1/real_pairs.csv") if (ROOT / "outputs/sec2_sequential_score_accumulation/run1/real_pairs.csv").exists() else None
    v21 = json.loads((ROOT / "outputs/sec2_sequential_score_accumulation/run1/verdict.json").read_text())
    got = f"주입 탐지 {tp['B']} → {tp['B-SEQ']}/{inj['B']:,}; 판정 {v21['outcome']}"
    add("2.8절 표 2-7a 시점 결합", "시점별 점수 누적: 주입 이상 탐지(정방향 엄격)", "248 → 63/4,008", got,
        (tp["B"], tp["B-SEQ"], inj["B"]) == (248, 63, 4008), f)
    f = "outputs/sec2_sequential_score_accumulation/run1/real_pairs_summary.csv"
    rs = csv(f).set_index(["budget", "arm"])
    nfa = csv("outputs/sec2_sequential_score_accumulation/run1/normal_false_alarms.csv")
    ev = nfa[nfa.context.eq("forward") & nfa.block.eq("evaluation") & nfa.budget.eq("1/120")].set_index("arm").policy_alarms
    got = f"정방향 엄격 운전변화 {ev['B']} → {ev['B-SEQ']}/176; 실제 상실 {rs.loc[('1/120', 'B-SEQ'), 'lost']}개"
    add("2.8절 표 2-7a 시점 결합", "시점별 점수 누적: 운전변화 경보, 실제 이상", "8 → 2, 20번 사이클 상실", got,
        (ev["B"], ev["B-SEQ"], rs.loc[("1/120", "B-SEQ"), "lost"]) == (8, 2, 1),
        f + ", normal_false_alarms.csv; 상실 사이클 번호는 real_pairs.csv")


def operating() -> None:
    f = "outputs/sec4_alarm_recheck_replay/within_day_consecutive_alarms.csv"
    wd = csv(f).set_index(["direction", "tier"])
    co = wd.xs("caution only (caution minus strict)", level="tier")
    got = f"정방향 {co.loc['forward', 'alarms']}/176 ({co.loc['forward', 'alarm_rate_pct']:.2f}%), 역방향 {co.loc['backward', 'alarms']}/176 ({co.loc['backward', 'alarm_rate_pct']:.2f}%)"
    add("4.2절 표 4-2", "주의 전용 경보 (같은 날 운전변화)", "14/176 (7.95%) · 3/176 (1.70%)", got,
        (co.loc["forward", "alarms"], co.loc["backward", "alarms"]) == (14, 3), f)
    s = wd.xs("strict 1/120", level="tier")
    c = wd.xs("caution 6/120", level="tier")
    got = (f"엄격 정방향 {s.loc['forward', 'alarms']}건 → 확정 {s.loc['forward', 'confirmed_by_next_cycle']}, "
           f"역방향 {s.loc['backward', 'alarms']}건 → 확정 {s.loc['backward', 'confirmed_by_next_cycle']}; "
           f"주의 {c.loc['forward', 'alarms']}건 중 이어진 쌍 {c.loc['forward', 'consecutive_pairs']}")
    add("4.2절", "재검사 규칙 재생 계산 (같은 날 운전변화)", "엄격 8 → 0, 역방향 2 → 0, 주의 22건 중 3쌍", got,
        (s.loc["forward", "confirmed_by_next_cycle"], s.loc["backward", "confirmed_by_next_cycle"],
         c.loc["forward", "consecutive_pairs"]) == (0, 0, 3), f)
    f = "outputs/sec4_alarm_recheck_replay/abnormal_confirmation_delay.csv"
    ab = csv(f).iloc[0]
    got = f"첫 경보 사이클 {ab.first_alarm_burst}, 확정 사이클 {ab.first_confirmed_burst}, 지연 {ab.confirmation_delay_s}초; 미탐 {ab.missed_ids}"
    add("4.2절", "이상 기록의 확정 지연", "한 사이클(약 8.8초) 늦어짐, 미탐 3·8·18번은 떨어져 있음", got,
        round(ab.confirmation_delay_s, 1) == 8.8 and ab.missed_ids == "[3, 8, 18]" and not ab.missed_adjacent_to_each_other, f)
    f = "outputs/sec4_alarm_recheck_replay/alarm_load_per_hour.csv"
    ld = csv(f).set_index("item").per_hour
    got = " · ".join(f"{x:.1f}" for x in ld.iloc[:5])
    add("4.2절", "시간당: 사이클 · 엄격 명목 · 주의 명목 · 엄격 정방향 실측 · (주의 정방향 실측)", "약 470 · 약 4 · 약 23 · 약 21 · —",
        got, round(ld.iloc[0], -1) == 470 and round(ld.iloc[1]) == 4 and round(ld.iloc[2]) == 23 and round(ld.iloc[3]) == 21, f)
    f = "outputs/sec2_sequential_score_accumulation/run1/budget_curve.csv"
    bc = csv(f)
    bc = bc[bc.direction.eq("forward") & bc.arm.eq("B")].set_index("cap")
    got = "; ".join(f"c={c}: 정상 {r.evaluation_alarms}/176, 주입 전류 강도 2 {r['SC-P01_s2_TP']}/334"
                    for c, r in bc.loc[[0, 2, 3, 4]].iterrows())
    add("4.2절 표 4-2, 4.3절 그림 4-1", "오경보 예산 c별 정상 경보와 주입 전류 변화 탐지 (정방향)",
        "c=0 8/176·53/334, c=2 22/176·112/334 (그림: c=3 약 15%·39%, c=4 약 27%·51%)", got,
        (bc.loc[0, "evaluation_alarms"], bc.loc[0, "SC-P01_s2_TP"], bc.loc[2, "evaluation_alarms"],
         bc.loc[2, "SC-P01_s2_TP"]) == (8, 53, 22, 112), f)
    f = "outputs/sec2_operating_point_audit/run1/A10_abnormal_detected.csv"
    det = csv(f)
    det = det[det.budget.eq("1/120")]
    mis = csv("outputs/sec2_operating_point_audit/run1/A10_abnormal_missed.csv")
    mis = mis[mis.budget.eq("1/120")]
    got = (f"첫 경보 점수/임계값 중앙 {det.ratio.median():.2f}배; 미탐 최대비 "
           + " · ".join(f"{x:.2f}" for x in mis.max_ratio_over_evaluable_n))
    add("3.6절 표 3-4", "첫 경보 시점 점수 ÷ 임계값, 미탐 3개의 0.3초 안 최대비", "중앙 7.0배; 0.28 · 0.62 · 0.40", got,
        round(det.ratio.median(), 1) == 7.0 and [round(x, 2) for x in mis.max_ratio_over_evaluable_n] == [0.28, 0.62, 0.40], f)
    f = "outputs/sec2_operating_point_audit/independent_recomputation.json"
    ind = json.loads((ROOT / f).read_text())
    got = f"{sum(v is True for k, v in ind.items() if k not in ('all_checks_pass', 'n_checks', 'method') and not isinstance(v, dict))}" \
          f" + 예산별 항목, 총 {ind['n_checks']}개, 전부 통과 {ind['all_checks_pass']}"
    add("6.3절 표 6-2", "프로젝트 코드 없이 다시 구현한 재계산", "22/22 일치", f"{ind['n_checks']}개 항목, 전부 통과 = {ind['all_checks_pass']}",
        ind["n_checks"] == 22 and ind["all_checks_pass"], f)


def main() -> None:
    channel_relations()
    time_axis()
    candidates()
    operating()
    if (ROOT / "outputs/sec2_synthetic_nn_read/analysis/threshold_free.csv").exists():
        synthetic_networks()
    if (ROOT / "records/synthetic_nn_first_study/training_history.csv").exists():
        first_study()
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    print(f"{int(out.agrees.sum())}/{len(out)} report numbers agree; wrote {OUT.relative_to(ROOT)}")
    bad = out[~out.agrees]
    if len(bad):
        print(bad.to_string(index=False))


if __name__ == "__main__":
    main()
