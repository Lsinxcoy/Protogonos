"""Metrics Collector."""
from __future__ import annotations
from typing import Any, Dict

class MetricsCollector:
    def __init__(self):
        self._counters: Dict[str, int] = {}
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, list] = {}
    def increment(self, name: str, value: int = 1):
        self._counters[name] = self._counters.get(name, 0) + value
    def set_gauge(self, name: str, value: float):
        self._gauges[name] = value
    def observe(self, name: str, value: float):
        if name not in self._histograms: self._histograms[name] = []
        self._histograms[name].append(value)
        if len(self._histograms[name]) > 1000: self._histograms[name] = self._histograms[name][-500:]
    def get_metrics(self) -> Dict[str, Any]:
        return {"counters": dict(self._counters), "gauges": dict(self._gauges),
                "histograms": {n: {"count": len(v), "mean": sum(v)/max(len(v),1),
                                 "min": min(v) if v else 0, "max": max(v) if v else 0}
                               for n, v in self._histograms.items()}}
