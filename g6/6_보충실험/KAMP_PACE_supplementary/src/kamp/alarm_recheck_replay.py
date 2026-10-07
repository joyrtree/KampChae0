# 역할: 4.2절: 재검사(다음 사이클 확인) 규칙의 재생 계산, 주의 전용 경보, 시간당 경보 부하
"""Report section 4.2 / table 4-2: replay of the proposed recheck rule on recorded alarms.

The recheck rule (an operating proposal, not part of PACE) confirms a strict alarm only when the
next cycle also raises a strict alarm. This module replays the rule on alarms that were already
recorded, without refitting anything:

* same-day normal controls (forward and backward, kamp.operating_point_audit A9): which alarms are
  consecutive, how many would be confirmed, and the caution-only alarms (caution minus strict);
* the abnormal recording (frozen protocol, A10): the first alarm, the first confirmed alarm and the
  delay between them from the burst start times;
* the alarm load per hour implied by the cycle rate, next to ISA-18.2 / EEMUA 191 guidance.

    PYTHONPATH=src python -m kamp.alarm_recheck_replay
"""
from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd

from kamp.data_audit import PROC

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "sec4_alarm_recheck_replay"
AUDIT = ROOT / "outputs" / "sec2_operating_point_audit" / "run1"
SAMPLE_S = 0.1


def _ids(text: str) -> list[int]:
    return sorted(ast.literal_eval(text))


def _pairs(ids: list[int]) -> list[tuple[int, int]]:
    s = set(ids)
    return [(b, b + 1) for b in ids if b + 1 in s]


def within_day() -> pd.DataFrame:
    a9 = pd.read_csv(AUDIT / "A9_within_day_report.csv")
    rows = []
    for direction, d in a9.groupby("direction", sort=False):
        strict = _ids(d[d.nominal_budget.eq("1/120")].report_alarm_ids.iloc[0])
        caution = _ids(d[d.nominal_budget.eq("6/120")].report_alarm_ids.iloc[0])
        report = int(d.report_bursts.iloc[0])
        for tier, ids in (("strict 1/120", strict), ("caution 6/120", caution),
                          ("caution only (caution minus strict)", sorted(set(caution) - set(strict)))):
            pairs = _pairs(ids)
            rows.append(dict(direction=direction, tier=tier, report_bursts=report, alarms=len(ids),
                             alarm_rate_pct=round(100 * len(ids) / report, 2), alarm_ids=str(ids),
                             consecutive_pairs=len(pairs), consecutive_pair_ids=str(pairs),
                             confirmed_by_next_cycle=len(pairs),
                             strict_subset_of_caution=set(strict) <= set(caution)))
    return pd.DataFrame(rows)


def abnormal() -> pd.DataFrame:
    man = pd.read_csv(PROC / "burst_split_manifest.csv")
    start = (man[man.recording.eq("abnormal")].set_index("burst").start_ts.pipe(pd.to_datetime))
    det = pd.read_csv(AUDIT / "A10_abnormal_detected.csv")
    miss = pd.read_csv(AUDIT / "A10_abnormal_missed.csv")
    rows = []
    for budget, d in det.groupby("budget", sort=False):
        first_n = d.set_index("abnormal_burst").first_alarm_prefix
        alarmed = sorted(first_n.index)
        pairs = _pairs(alarmed)
        b0 = alarmed[0]
        c = pairs[0][0]
        t_first = start[b0] + pd.Timedelta(seconds=(first_n[b0] - 1) * SAMPLE_S)
        t_conf = start[c + 1] + pd.Timedelta(seconds=(first_n[c + 1] - 1) * SAMPLE_S)
        missed = sorted(miss[miss.budget.eq(budget)].abnormal_burst)
        rows.append(dict(budget=budget, abnormal_bursts=21, alarmed=len(alarmed), alarmed_ids=str(alarmed),
                         missed_ids=str(missed), missed_adjacent_to_each_other=any(b + 1 in missed for b in missed),
                         first_alarm_burst=b0, first_alarm_s_into_cycle=round((first_n[b0] - 1) * SAMPLE_S, 1),
                         first_confirmed_burst=c + 1,
                         confirmation_delay_s=round((t_conf - t_first).total_seconds(), 2),
                         consecutive_alarm_pairs=len(pairs)))
    return pd.DataFrame(rows)


def alarm_load(wd: pd.DataFrame) -> pd.DataFrame:
    man = pd.read_csv(PROC / "burst_split_manifest.csv")
    n = man[man.recording.eq("normal")]
    st, en = pd.to_datetime(n.start_ts), pd.to_datetime(n.end_ts)
    per_hour = len(n) / ((en.max() - st.min()).total_seconds() / 3600)
    fwd = wd[wd.direction.eq("forward")].set_index("tier")
    rows = [dict(item="cycles per hour (599 normal cycles over the normal record)", per_hour=round(per_hour, 1))]
    for label, rate in (("strict nominal budget 1/120", 1 / 120), ("caution nominal budget 6/120", 6 / 120),
                        ("strict, same-day forward measured", fwd.loc["strict 1/120", "alarms"] / 176),
                        ("caution, same-day forward measured", fwd.loc["caution 6/120", "alarms"] / 176)):
        rows.append(dict(item=label, per_hour=round(rate * per_hour, 1)))
    rows += [dict(item="ISA-18.2: acceptable average per operator", per_hour=6.0),
             dict(item="ISA-18.2: manageable maximum per operator", per_hour=12.0),
             dict(item="EEMUA 191: 144 per day (1 per 10 min)", per_hour=6.0)]
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    wd = within_day()
    wd.to_csv(OUT / "within_day_consecutive_alarms.csv", index=False)
    abnormal().to_csv(OUT / "abnormal_confirmation_delay.csv", index=False)
    alarm_load(wd).to_csv(OUT / "alarm_load_per_hour.csv", index=False)
    for f in sorted(OUT.glob("*.csv")):
        print(f"wrote {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
