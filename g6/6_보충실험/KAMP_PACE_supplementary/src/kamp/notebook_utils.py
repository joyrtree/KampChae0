# 역할: 노트북 단계 실행과 상세 로그 저장 (메인 제출 패키지와 같은 파일)
"""Helper for RUN_ALL.ipynb: run one pipeline step and keep its detailed log in a file,
so the notebook shows one line per step instead of pages of diagnostic print-out."""

from __future__ import annotations

import contextlib
import time

from kamp.data_audit import ROOT

LOGS = ROOT / "outputs" / "logs"
#: summary folders that two steps write into without creating them first
SUMMARY_DIRS = (ROOT / "outputs" / "summaries" / "preprocessing_checks",
                ROOT / "outputs" / "summaries" / "pace_model")


def prepare_dirs() -> None:
    for d in (LOGS, *SUMMARY_DIRS):
        d.mkdir(parents=True, exist_ok=True)


def run_step(name: str, func, *args, **kwargs):
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"{name}.log"
    t0 = time.perf_counter()
    with open(log, "w", encoding="utf-8") as fh, contextlib.redirect_stdout(fh), \
            contextlib.redirect_stderr(fh):
        result = func(*args, **kwargs)
    print(f"[완료] {name}  ({time.perf_counter() - t0:.1f}초, 상세 로그: {log.relative_to(ROOT).as_posix()})")
    return result
