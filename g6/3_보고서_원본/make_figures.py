"""Figures for the final report. Reads committed result files only; no model is fit.

Run from the repo root:  PYTHONPATH=src python "g6/3_보고서_원본/make_figures.py"
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

import kamp.key_results as kr
from kamp.features import load_canonical_bursts

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)
for _f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
           "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    if Path(_f).exists():
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
BLUE, RED, GREY, LIGHT, INK = "#2a6fdb", "#d1495b", "#8a8a84", "#c9c9c3", "#222222"
MAN = pd.read_csv(ROOT / "data" / "processed" / "split_manifest_v1.csv")
DPI = 180


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI, bbox_inches="tight")
    plt.close(fig)


def fig_raw_to_cycles():
    s = load_canonical_bursts("normal")
    t = (s.ts - s.ts.iloc[0]).dt.total_seconds()
    w = t <= 40
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.8), gridspec_kw={"width_ratios": [1.6, 1]})
    for b, g in s[w].groupby("burst"):
        ax[0].plot(t[g.index], g.AI2_Current, color=BLUE if b % 2 == 0 else "#7aa6ec", lw=1.4)
        ax[0].axvspan(t[g.index].min(), t[g.index].max(), color="#e6efff", zorder=0)
    ax[0].set_xlabel("정상 기록 시작 후 시간 (초)")
    ax[0].set_ylabel("전류 AI2")
    ax[0].set_title("① 0.1초 간격 측정이 몇 초씩 이어지고 끊긴다 → 한 덩어리 = 프레스 1사이클(버스트)",
                    fontsize=10.5, loc="left")
    bins = np.arange(0.5, 51.5, 3)
    n = MAN[MAN.recording == "normal"].n_samples
    a = MAN[MAN.recording == "abnormal"].n_samples
    ax[1].hist(n, bins=bins, weights=np.full(len(n), 100 / len(n)), color=GREY, alpha=0.8, label=f"정상 {len(n)}개")
    ax[1].hist(a, bins=bins, weights=np.full(len(a), 100 / len(a)), color=RED, alpha=0.6, label=f"이상 {len(a)}개")
    ax[1].set_xlabel("사이클 길이 (샘플 수, 최대 50 = 4.9초)")
    ax[1].set_ylabel("사이클 비율 (%)")
    ax[1].set_title("② 사이클 길이 분포: 판단에 쓸 수 있는 앞부분은 짧다", fontsize=10.5, loc="left")
    ax[1].legend(frameon=False)
    fig.tight_layout()
    save(fig, "fig1_1_raw_to_cycles.png")


def fig_normal_structure():
    nm = MAN[MAN.recording == "normal"]
    ab = MAN[MAN.recording == "abnormal"]
    low = nm.regime == "R_LOW"
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.scatter(nm[~low].rms_AI2, nm[~low].rms_AI0, s=10, color=GREY, alpha=0.6, label="정상 운전")
    ax.scatter(nm[low].rms_AI2, nm[low].rms_AI0, s=10, color="#e0a458", alpha=0.7,
               label=f"정상 중 저진폭 운전 구간 ({int(low.sum())}개)")
    ax.scatter(ab.rms_AI2, ab.rms_AI0, s=34, color=RED, edgecolor="white", label="이상 기록 (21개)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("사이클 전류 RMS (AI2, 로그)")
    ax.set_ylabel("사이클 진동 RMS (AI0, 로그)")
    ax.set_title("정상은 전류가 클수록 진동도 크다(기울기 0.687) — 이상 기록은 이 관계를 벗어난다(−0.303)",
                 fontsize=10.5, loc="left")
    ax.legend(frameon=False, fontsize=9)
    save(fig, "fig1_2_normal_structure.png")


def fig_split_timeline():
    fig, ax = plt.subplots(2, 1, figsize=(11, 3.2))
    parts = [(0, 351, "학습 0–351 (352개) · 정상 분포 추정", BLUE),
             (352, 471, "검증 352–471 (120개)\n임계값 · 확률 보정", "#7aa6ec"),
             (472, 598, "테스트 472–598 (127개)\n최종 평가", "#3d9970")]
    for lo, hi, lab, c in parts:
        ax[0].barh(0, hi - lo + 1, left=lo, color=c, height=0.7)
        ax[0].text((lo + hi) / 2, 0, lab, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
    ax[0].set_xlim(0, 600); ax[0].set_yticks([])
    ax[0].set_title("정상 기록 76.9분 = 사이클 599개 (시간 순서)", fontsize=10.5, loc="left")
    ax[0].spines["left"].set_visible(False)
    for i, (blk, c) in enumerate([("블록 A · 사이클 0–6", "#d1495b"), ("블록 B · 사이클 7–13", "#e07a5f"),
                                  ("블록 C · 사이클 14–20", "#f2a07b")]):
        ax[1].barh(0, 7, left=i * 7, color=c, height=0.7)
        ax[1].text(i * 7 + 3.5, 0, blk, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
    ax[1].set_xlim(0, 21); ax[1].set_yticks([]); ax[1].set_xticks([])
    ax[1].set_title("이상 기록 2.8분 = 사이클 21개 → 폴드마다 한 블록은 확률 보정, 한 블록은 평가 (PACE는 이상으로 학습하지 않음)",
                    fontsize=10.5, loc="left")
    ax[1].spines["left"].set_visible(False); ax[1].spines["bottom"].set_visible(False)
    fig.tight_layout()
    save(fig, "fig1_3_split_timeline.png")


def fig_dilemma():
    d = kr.detection_by_decision_time()
    style = {"PACE": dict(color=BLUE, lw=3, marker="o", ls="-"),
             "기본1": dict(color="#555555", lw=1.4, marker="s", ls="-"),
             "기본2": dict(color="#555555", lw=1.4, marker="^", ls=":"),
             "기본3": dict(color="#8a8a84", lw=1.4, marker="D", ls="-."),
             "기본4": dict(color="#b0b0aa", lw=1.4, marker="o", ls="--"),
             "기본5": dict(color="#b0b0aa", lw=1.4, marker="x", ls="--")}
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
    for col, budget in enumerate(["엄격 (1/120)", "주의 (6/120)"]):
        b = d[d["오경보_예산"] == budget]
        for name, g in b.groupby("모델", sort=False):
            st = style[name.split(" ")[0]]
            axes[0, col].plot(g["판정_시점(초)"], g["이상_탐지(21개_중)"], label=name, ms=6, **st)
            axes[1, col].plot(g["판정_시점(초)"], g["정상_오경보(381판정_중)"], label=name, ms=6, **st)
        pace = b[b["모델"].str.startswith("PACE")]
        for x, y, fp in zip(pace["판정_시점(초)"], pace["이상_탐지(21개_중)"], pace["정상_오경보(381판정_중)"]):
            axes[0, col].annotate(f"{y:g}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center",
                                  color=BLUE, fontweight="bold")
            axes[1, col].annotate(f"{fp:g}", (x, fp), textcoords="offset points", xytext=(0, 8), ha="center",
                                  color=BLUE, fontweight="bold")
        axes[0, col].set_title(f"오경보 예산 {budget}", fontsize=11.5, loc="left")
        axes[0, col].set_ylim(0, 21); axes[1, col].set_ylim(-0.5, 14)
        for r in range(2):
            axes[r, col].grid(alpha=0.25)
        axes[1, col].set_xticks([0.1, 0.2, 0.3]); axes[1, col].set_xlabel("판정을 마치는 시점 (사이클 시작 후 초)")
    axes[0, 0].set_ylabel("이상 21개 중 탐지 (많을수록 좋음)")
    axes[1, 0].set_ylabel("정상 381판정 중 오경보 (적을수록 좋음)")
    axes[0, 1].legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.suptitle("0.1초에는 기본 모델도 PACE와 비슷하게 잡는다. 판정을 0.3초까지 늘리며 오경보 0을 지키고 18개까지 늘어난 것은 PACE뿐",
                 fontsize=11.5, x=0.01, ha="left")
    fig.tight_layout()
    save(fig, "fig2_3_dilemma_by_time.png")


def fig_joint_budget():
    p = pd.read_csv(ROOT / "results" / "exp022" / "run1" / "ablation_summary.csv").set_index("detector")
    items = [("검증 정상 120개 중 경보\n(예산 6회)", "val_alarms_6"),
             ("테스트 정상 381판정 중\n오경보", "FP_6"),
             ("같은 날 운전변화 176개 중\n오경보 (정방향)", "wd_fwd_6")]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, (t, col) in zip(axes, items):
        vals = [p.loc["ABL-INDEP", col], p.loc["PACE-FULL", col]]
        ax.bar(["시점마다\n예산 따로", "공동 예산\n(PACE)"], vals, color=[GREY, BLUE], width=0.6)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:g}", ha="center", va="bottom", fontsize=11, fontweight="bold")
        ax.set_title(t, fontsize=10)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    fig.suptitle("판정 기회를 3번으로 늘려도 오경보 예산을 하나로 묶으면 오경보가 쌓이지 않는다 (주의 예산 6/120)",
                 fontsize=11.5, x=0.01, ha="left")
    fig.tight_layout()
    save(fig, "fig2_1_joint_budget.png")


def fig_structure():
    mods = [
        ("① 정밀도 통일 · 사이클 분할   [팀 모듈]", "두 파일의 저장 정밀도 차이 제거, 0.2초 넘는 간격에서 사이클 분리", "수집 누수 차단"),
        ("② 0.1–0.3초 인과 특징   [팀 모듈]", "사이클 처음 2·3·4샘플만 사용, 3채널 × 5통계 = 15개 특징", "사이클 시작 직후 판단"),
        ("마할라노비스 거리   [기존 기법 · 핵심 점수]", "정상 352개 사이클의 평균·공분산으로 '정상에서 벗어난 정도' 계산", "이상 이력 없이 학습"),
        ("③ 순차 공동 예산 경보   [팀 모듈 · 핵심]", "0.1→0.2→0.3초 순서로 판정, 세 판정이 오경보 예산 하나를 나눠 씀", "빨리 보되 오경보는 예산 안"),
        ("④ 확률 보정 · 판단 보류   [팀 모듈]", "0.3초 점수 → 이상 확률(Platt), 1샘플 사이클은 보류", "검사 우선순위 · 경보 등급"),
    ]
    fig, ax = plt.subplots(figsize=(10.5, 6.4))
    ax.set_xlim(0, 10.5); ax.set_ylim(0, 6.4); ax.axis("off")
    ax.text(0.1, 6.15, "PACE = 마할라노비스 거리(기존) + 팀 모듈 4개", fontsize=13.5, fontweight="bold", color=INK)
    for i, (name, body, role) in enumerate(mods):
        y = 5.0 - i * 1.08
        core = i == 3
        base = i == 2
        ax.add_patch(FancyBboxPatch((0.1, y), 6.6, 0.85, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=("#e6efff" if core else "#f4f4f2" if base else "white"),
                                    ec=(BLUE if core else GREY), lw=2.2 if core else 1.2))
        ax.text(0.3, y + 0.55, name, fontsize=11, fontweight="bold", color=INK)
        ax.text(0.3, y + 0.2, body, fontsize=9.5, color=INK)
        ax.text(7.05, y + 0.38, role, fontsize=10.5, color=BLUE if core else "#444", fontweight="bold" if core else None)
        ax.plot([6.72, 6.98], [y + 0.42, y + 0.42], color=GREY, lw=1, ls="--")
        if i < 4:
            ax.annotate("", xy=(3.4, y - 0.2), xytext=(3.4, y), arrowprops=dict(arrowstyle="->", color=GREY))
    ax.text(0.1, 0.05, "출력: 사이클마다 이상 확률 · 경보 등급(엄격/주의/정상/보류) · 첫 경보 시점(0.1/0.2/0.3초)",
            fontsize=10.5, fontweight="bold", color=INK)
    save(fig, "fig2_2_pace_structure.png")


def fig_ablation():
    s = pd.read_csv(ROOT / "results" / "exp022" / "run1" / "ablation_summary.csv").set_index("detector")
    items = [("F1 (주의 예산)", "F1_6", "높을수록 좋음"), ("테스트 정상 오경보 /381 (주의)", "FP_6", "낮을수록 좋음"),
             ("첫 경보 시점 중앙값 (초)", "latency_median_s_1", "낮을수록 좋음"), ("확률 오차 Brier", "brier", "낮을수록 좋음")]
    fig, axes = plt.subplots(1, 4, figsize=(11.5, 3.3))
    for ax, (t, col, note) in zip(axes, items):
        vals = [s.loc["PLAIN-MD", col], s.loc["PACE-FULL", col]]
        ax.bar(["맨 마할라노비스", "PACE"], vals, color=[GREY, BLUE], width=0.6)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:g}", ha="center", va="bottom", fontsize=10, fontweight="bold")
        ax.set_title(t, fontsize=10); ax.set_xlabel(note, fontsize=8.5)
        ax.set_yticks([]); ax.spines["left"].set_visible(False)
    fig.suptitle("모듈 4개를 붙이면 F1 · 오경보 · 판단 속도 · 확률 정확도가 모두 좋아진다", fontsize=12, x=0.01, ha="left")
    fig.tight_layout()
    save(fig, "fig2_4_ablation.png")


def fig_importance():
    d = kr.feature_importance().iloc[::-1]
    labels = [f"{c} · {s}" for c, s in zip(d["채널"], d["통계량"])]
    v = d["섞었을_때_AUROC_감소"]
    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.barh(labels, v, color=[BLUE if c.startswith("전류") else GREY for c in d["채널"]])
    for y, x in enumerate(v):
        ax.text(max(x, 0) + 0.005, y, f"{x:.3f}", va="center", fontsize=8.5)
    cur = v[d["채널"].str.startswith("전류")].sum(); vib = v[~d["채널"].str.startswith("전류")].sum()
    ax.set_title(f"전류 특징이 중요도 1–5위 (채널 합: 전류 {cur:.2f} vs 진동 {vib:.2f})", fontsize=12, loc="left")
    ax.set_xlabel("특징 하나를 섞었을 때 AUROC 감소 (20회 × 3폴드 평균)")
    save(fig, "fig3_1_feature_importance.png")


def fig_interaction():
    d = pd.read_csv(ROOT / "results" / "g3" / "exp011_interaction_2d.csv")
    d = d[(d.arm == "B") & (d.grid_role == "primary") & (d.evidence_status == "selection/development")
          & (d.budget == "6/120 = 5.00%") & (d.cell != "unevaluable_at_n4")]
    lv = ["LOW", "MID", "HIGH"]; kor = {"LOW": "낮음", "MID": "중간", "HIGH": "높음"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, side, title, cmap in [(axes[0], "normal_FP", "검증 정상의 오경보 (주의 예산)", "Blues"),
                                   (axes[1], "abnormal_FN", "이상 사이클의 미탐", "Reds")]:
        g = d[d.side == side]
        rate = np.full((3, 3), np.nan); txt = [["" for _ in lv] for _ in lv]
        for r in g.itertuples():
            i, j = lv.index(r.bin_y), lv.index(r.bin_x)
            rate[i, j] = r.rate_pct
            txt[i][j] = f"{r.count}/{r.exposure_bursts}"
        ax.imshow(np.nan_to_num(rate, nan=0), cmap=cmap, vmin=0, vmax=100 if side == "abnormal_FN" else 30,
                  origin="lower")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, txt[i][j] or "없음", ha="center", va="center", fontsize=11,
                        color="white" if np.nan_to_num(rate[i, j]) > 60 else INK,
                        fontweight="bold" if txt[i][j] and not txt[i][j].startswith("0/") else None)
        ax.set_xticks(range(3)); ax.set_xticklabels([kor[x] for x in lv])
        ax.set_yticks(range(3)); ax.set_yticklabels([kor[x] for x in lv])
        ax.set_xlabel("전류 수준 (0.3초 RMS)"); ax.set_ylabel("진동 수준 (0.3초 RMS)")
        ax.set_title(title, fontsize=11, loc="left")
    fig.suptitle("오경보는 '전류 높음 × 진동 높음' 정상 운전에만 모였다 (6/38, 나머지 0/78). 미탐 3건은 한 칸에 몰리지 않는다",
                 fontsize=11.5, x=0.01, ha="left")
    fig.tight_layout()
    save(fig, "fig3_2_interaction_grid.png")


def fig_budget_curve():
    d = pd.read_csv(ROOT / "results" / "exp021" / "run1" / "budget_curve.csv")
    b = d[(d.direction == "forward") & (d.arm == "B")].sort_values("cap")
    fa = b.evaluation_alarms / b.evaluation_bursts * 100
    det = b["SC-P01_s2_TP"] / b["SC-P01_s2_den"] * 100
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot(fa, det, color=GREY, marker="o", zorder=1)
    for c, x, y in zip(b.cap, fa, det):
        hl = c in (0, 2)
        ax.scatter([x], [y], s=80 if hl else 30, color=BLUE if hl else GREY, zorder=2)
        ax.annotate(f"c={c}" + (" 엄격" if c == 0 else " 주의" if c == 2 else ""), (x, y),
                    textcoords="offset points", xytext=(-10, 8), ha="right", fontsize=9)
    ax.set_xlabel("같은 날 정상 운전의 오경보율 (%, 176개)")
    ax.set_ylabel("주입한 전류 변화(강도 2) 탐지율 (%)")
    ax.set_title("예산 c를 3→4로 올리면 정상 오경보가 27→47/176으로 뛴다", fontsize=12, loc="left")
    ax.grid(alpha=0.3)
    save(fig, "fig4_1_budget_curve.png")


if __name__ == "__main__":
    for f in OUT.glob("*.png"):
        f.unlink()
    fig_raw_to_cycles(); fig_normal_structure(); fig_split_timeline(); fig_dilemma(); fig_joint_budget()
    fig_structure(); fig_ablation(); fig_importance(); fig_interaction(); fig_budget_curve()
    print(sorted(p.name for p in OUT.iterdir()))
