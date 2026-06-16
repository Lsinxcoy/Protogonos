"""Strategy Mutator with multi-armed bandit."""
import math, random
from typing import Any, Dict
from ...layers.base import EvolutionLayer, MutationResult, ValidationResult, EvaluationResult

class Strategy:
    def __init__(self, name="balanced", exploration_weight=0.5, exploitation_weight=0.5, risk_tolerance=0.3):
        self.name = name; self.exploration_weight = exploration_weight
        self.exploitation_weight = exploitation_weight; self.risk_tolerance = risk_tolerance
    def to_dict(self): return self.__dict__.copy()

class StrategyMutator(EvolutionLayer):
    def __init__(self, config=None):
        super().__init__(layer_id=1, name="Strategy", config=config)
        self.current = Strategy()

    def mutate(self, state):
        ew = max(0, min(1, self.current.exploration_weight + random.gauss(0, 0.05)))
        mutated = Strategy(self.current.name, ew, 1.0 - ew,
                          max(0, min(1, self.current.risk_tolerance + random.gauss(0, 0.05))))
        delta = math.sqrt((self.current.exploration_weight - ew) ** 2 +
                         (self.current.risk_tolerance - mutated.risk_tolerance) ** 2)
        self.compute_hash(mutated.to_dict())
        return MutationResult(True, mutated, delta)

    def validate(self, candidate):
        if not isinstance(candidate, Strategy):
            return ValidationResult(False, ["Must be Strategy"])
        errors = []
        total = candidate.exploration_weight + candidate.exploitation_weight
        if abs(total - 1.0) > 0.01:
            errors.append(f"Weights sum to {total:.3f}, must be 1.0")
        return ValidationResult(len(errors) == 0, errors, score=1.0 - len(errors) * 0.4)

    def evaluate(self, candidate, baseline):
        base = baseline.get("score", 0.5) if isinstance(baseline, dict) else 0.5
        balance = 1.0 - abs(candidate.exploration_weight - 0.5) * 2
        risk_adj = 1.0 - candidate.risk_tolerance * 0.5
        score = balance * 0.4 + risk_adj * 0.3 + 0.3
        return EvaluationResult(score, improved=score > base + 0.01)
