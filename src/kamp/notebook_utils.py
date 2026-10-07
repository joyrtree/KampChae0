"""Helper for RUN_ALL.ipynb: run one pipeline step and keep its detailed log in a file,
so the notebook shows one line per step instead of pages of diagnostic print-out."""

from __future__ import annotations

import contextlib
import time

from kamp.data_audit import ROOT

LOGS = ROOT / "results" / "logs"
#: summary folders that two steps write into without creating them first
SUMMARY_DIRS = (ROOT / "research" / "experiments" / "EXP-001",
                ROOT / "research" / "experiments" / "EXP-004")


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
