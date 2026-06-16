"""Strategy Validator."""
from ...layers.base import ValidationResult

class StrategyValidator:
    def validate(self, candidate, params=None):
        errors = []
        if not hasattr(candidate, "exploration_weight"): errors.append("Missing exploration_weight")
        return ValidationResult(len(errors) == 0, errors, score=1.0 - len(errors)*0.4)
