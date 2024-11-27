"""A tiny pipeline runner with row-count checkpoints between steps."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

import pandas as pd

log = logging.getLogger(__name__)


@dataclass
class StepReport:
    name: str
    rows_in: int
    rows_out: int
    duration_s: float


@dataclass
class PipelineReport:
    name: str
    steps: List[StepReport] = field(default_factory=list)
    total_s: float = 0.0

    def summary(self) -> str:
        lines = [f"pipeline '{self.name}' finished in {self.total_s:.1f}s"]
        for s in self.steps:
            delta = s.rows_out - s.rows_in
            lines.append(
                f"  {s.name:20s} {s.rows_in:>10,} -> {s.rows_out:>10,} "
                f"({delta:+,} rows, {s.duration_s:.1f}s)"
            )
        return "\n".join(lines)


class Pipeline:
    """Chain callables that each take a DataFrame and return a DataFrame."""

    def __init__(self, name: str):
        self.name = name
        self._steps: List[tuple[str, Callable[[pd.DataFrame], pd.DataFrame]]] = []

    def step(self, name: str, fn: Callable[[pd.DataFrame], pd.DataFrame]) -> "Pipeline":
        self._steps.append((name, fn))
        return self

    def run(self, df: pd.DataFrame) -> tuple[pd.DataFrame, PipelineReport]:
        start = time.monotonic()
        report = PipelineReport(name=self.name)
        current = df
        for name, fn in self._steps:
            t0 = time.monotonic()
            rows_in = len(current)
            current = fn(current)
            if not isinstance(current, pd.DataFrame):
                raise TypeError(f"step '{name}' did not return a DataFrame")
            report.steps.append(
                StepReport(
                    name=name,
                    rows_in=rows_in,
                    rows_out=len(current),
                    duration_s=time.monotonic() - t0,
                )
            )
            log.info(
                "%s: %s rows %d -> %d", self.name, name, rows_in, len(current)
            )
        report.total_s = time.monotonic() - start
        return current, report
