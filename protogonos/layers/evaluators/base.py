"""Base evaluator."""
from ...layers.base import EvaluationResult

class BaseEvaluator:
    def evaluate(self, candidate, baseline=None):
        base = baseline.get("score", 0.0) if isinstance(baseline, dict) else 0.0
        return EvaluationResult(0.5, improved=0.5 > base)
