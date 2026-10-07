"""Figures for the G6 final report. Reads committed result files only; no model is fit.

Run from the repo root:  python g6/report/make_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "g6" / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
from matplotlib import font_manager
for _f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    if Path(_f).exists():
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, GREY, INK = "#2a6fdb", "#9a9a92", "#222222"


def fig_structure():
    mods = [
        ("① 정밀도 통일 · 버스트 분할  [우리 모듈]", "두 파일의 수치 정밀도 차이 제거, 0.2초 초과 간격에서 사이클 분리", "Pain ④ 수집 누수 차단"),
        ("② 인과 프리픽스 특징 v_n  [우리 모듈]", "사이클 처음 2·3·4샘플(0.1·0.2·0.3초)만, 3채널 × 5통계 = 15차원", "Pain ③ 늦은 판단 해결"),
        ("③ 마할라노비스 거리 s_n  [기존 기법]", "정상 352버스트로 중심·공분산 추정, 의사역행렬 사용", "Pain ① 이상 이력 부족 해결"),
        ("④ 순차 공동 예산 경보  [우리 모듈 · 핵심]", "0.1→0.2→0.3초 순차 판정, 세 시점 합계 오경보 ≤ 예산 α", "Pain ② 정상 변화 오경보 통제"),
        ("⑤ Platt 확률 보정 + 판단 보류  [우리 모듈]", "점수 s_4 → 이상 확률 p, 1–3샘플 사이클은 보류", "검사 우선순위 · 경보 등급"),
    ]
    fig, ax = plt.subplots(figsize=(10, 6.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.4); ax.axis("off")
    ax.text(0.1, 6.15, "PACE: 마할라노비스 거리(기존) + 우리 모듈 4개 → 사이클 0.3초 안 조기경보",
            fontsize=13, fontweight="bold", color=INK)
    for i, (name, body, pain) in enumerate(mods):
        y = 5.0 - i * 1.08
        core = i == 3
        ax.add_patch(FancyBboxPatch((0.1, y), 6.2, 0.85, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=("#e6efff" if core else "white"), ec=(BLUE if core else GREY), lw=2 if core else 1.2))
        ax.text(0.3, y + 0.55, name, fontsize=11, fontweight="bold", color=INK)
        ax.text(0.3, y + 0.2, body, fontsize=9.5, color=INK)
        ax.text(6.6, y + 0.38, pain, fontsize=10, color="#444444")
        ax.plot([6.3, 6.55], [y + 0.42, y + 0.42], color=GREY, lw=1, ls="--")
        if i < 4:
            ax.annotate("", xy=(3.2, y - 0.2), xytext=(3.2, y), arrowprops=dict(arrowstyle="->", color=GREY))
    ax.text(0.1, 0.05, "출력: 버스트마다 이상 확률 · 경보 등급(엄격/주의/보류) · 첫 경보 시점(0.1/0.2/0.3초)",
            fontsize=10.5, fontweight="bold", color=INK)
    fig.savefig(OUT / "fig2_1_pace_structure.png", dpi=180, bbox_inches="tight"); plt.close(fig)


def fig_importance():
    d = pd.read_csv(ROOT / "results" / "g3" / "exp010_permutation_importance.csv")
    b = d[d.arm == "B"].sort_values("importance_mean")
    names = {"AI0_Vibration": "진동 AI0", "AI1_Vibration": "진동 AI1", "AI2_Current": "전류"}
    stats = {"mean": "평균", "sd": "표준편차", "min": "최소", "max": "최대", "mad1": "평균절대차분"}
    labels = [f"{names[c]} · {stats[s]}" for c, s in zip(b.channel, b.statistic)]
    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.barh(labels, b.importance_mean, color=[BLUE if c == "AI2_Current" else GREY for c in b.channel])
    for y, v in enumerate(b.importance_mean):
        ax.text(max(v, 0) + 0.005, y, f"{v:.3f}", va="center", fontsize=8.5)
    cur = b[b.channel == "AI2_Current"].importance_mean.sum(); vib = b[b.channel != "AI2_Current"].importance_mean.sum()
    ax.set_title(f"전류 특징이 중요도 1–5위 (채널 합: 전류 {cur:.2f} vs 진동 {vib:.2f})", fontsize=12, loc="left")
    ax.set_xlabel("순열 중요도 = 특징을 섞었을 때 AUROC 감소량 (20회 × 3폴드 평균)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "fig3_1_feature_importance.png", dpi=180, bbox_inches="tight"); plt.close(fig)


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
    ax.set_xlabel("하루 내 정상 오경보율 (%, 평가 176버스트)")
    ax.set_ylabel("합성 전류 이동(강도 2) 탐지율 (%)")
    ax.set_title("예산 c를 3→4로 올리면 정상 오경보가 27→47/176으로 뛴다", fontsize=12, loc="left")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.3)
    fig.savefig(OUT / "fig4_1_budget_curve.png", dpi=180, bbox_inches="tight"); plt.close(fig)


def fig_ablation():
    s = pd.read_csv(ROOT / "results" / "exp022" / "run1" / "ablation_summary.csv")
    s = s[s.detector.isin(["PACE-FULL", "PLAIN-MD"])].set_index("detector")
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2))
    items = [("F1 (주의 예산)", "F1_6", "높을수록 좋음"), ("시험 정상 오경보 /381 (주의)", "FP_6", "낮을수록 좋음"),
             ("판단 시점 중앙값 (초)", "latency_median_s_1", "낮을수록 좋음"), ("Brier", "brier", "낮을수록 좋음")]
    for ax, (t, col, note) in zip(axes, items):
        vals = [s.loc["PLAIN-MD", col], s.loc["PACE-FULL", col]]
        ax.bar(["맨 마할라노비스", "PACE"], vals, color=[GREY, BLUE])
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:g}", ha="center", va="bottom", fontsize=9)
        ax.set_title(t, fontsize=10); ax.set_xlabel(note, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("모듈 4개를 붙이면 F1·오경보·판단 속도·확률 정확도가 모두 좋아진다 (EXP-022)", fontsize=12, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / "fig2_2_ablation.png", dpi=180, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    fig_structure(); fig_importance(); fig_budget_curve(); fig_ablation()
    print(sorted(p.name for p in OUT.iterdir()))
