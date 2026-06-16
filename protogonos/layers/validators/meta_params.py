"""Meta-Parameters Validator."""
from ...layers.base import ValidationResult

class MetaParamsValidator:
    def validate(self, candidate, params=None):
        errors = []
        if not hasattr(candidate, "mutation_rate"): errors.append("Missing mutation_rate")
        return ValidationResult(len(errors) == 0, errors, score=1.0 - len(errors)*0.3)
