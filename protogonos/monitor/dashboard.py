"""Evolution Dashboard."""
from __future__ import annotations
import time
from typing import Any, Dict, Optional

class ProtogonosDashboard:
    def __init__(self, name: str = "Protogonos Dashboard"):
        self.name = name; self._metrics_cache: Dict[str, Any] = {}
        self._last_update: float = 0.0
    def update_metric(self, name: str, value: Any):
        self._metrics_cache[name] = {"value": value, "timestamp": time.time()}
        self._last_update = time.time()
    def update_metrics(self, metrics: Dict[str, Any]):
        for name, value in metrics.items(): self.update_metric(name, value)
    def get_metric(self, name: str) -> Optional[Any]:
        return self._metrics_cache.get(name, {}).get("value")
    def get_health(self) -> float:
        scores = []
        for m in ["cpu_usage", "memory_usage", "error_rate"]:
            v = self.get_metric(m)
            if v is not None:
                scores.append(max(0, 100 - v) if m != "error_rate" else max(0, 100 - v * 1000))
        return sum(scores) / len(scores) if scores else 50.0
    def get_summary(self) -> Dict:
        return {"name": self.name, "cached_metrics": len(self._metrics_cache),
                "last_update": self._last_update, "health": self.get_health()}
