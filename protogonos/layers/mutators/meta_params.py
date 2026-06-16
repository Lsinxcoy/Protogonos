"""Meta-Parameters Mutator with Gaussian perturbation."""
import random
from typing import Any, Dict
from ...layers.base import EvolutionLayer, MutationResult, ValidationResult, EvaluationResult

class MetaParams:
    def __init__(self, mutation_rate=0.1, selection_pressure=0.7, diversity_weight=0.3,
                 exploration_bonus=0.05, convergence_threshold=0.001):
        self.mutation_rate = mutation_rate
        self.selection_pressure = selection_pressure
        self.diversity_weight = diversity_weight
        self.exploration_bonus = exploration_bonus
        self.convergence_threshold = convergence_threshold
    def to_dict(self): return self.__dict__.copy()

RANGES = {"mutation_rate": (0.01, 0.5), "selection_pressure": (0.3, 1.0),
          "diversity_weight": (0.0, 1.0), "exploration_bonus": (0.0, 0.2)}

class MetaParamsMutator(EvolutionLayer):
    def __init__(self, config=None):
        super().__init__(layer_id=0, name="MetaParams", config=config)
        self.params = MetaParams()

    def mutate(self, state):
        key = random.choice(list(RANGES.keys()))
        lo, hi = RANGES[key]
        cur = getattr(self.params, key)
        noise = random.gauss(0, 0.05 * (hi - lo))
        new_val = max(lo, min(hi, cur + noise))
        mutated = MetaParams(**self.params.to_dict())
        setattr(mutated, key, new_val)
        self.compute_hash(mutated.to_dict())
        return MutationResult(True, mutated, abs(new_val - cur))

    def validate(self, candidate):
        if not isinstance(candidate, MetaParams):
            return ValidationResult(False, ["Must be MetaParams"])
        errors = []
        if candidate.mutation_rate <= 0 or candidate.mutation_rate > 1.0:
            errors.append("mutation_rate out of bounds")
        if candidate.selection_pressure < 0.3 or candidate.selection_pressure > 1.0:
            errors.append("selection_pressure out of bounds")
        return ValidationResult(len(errors) == 0, errors, score=1.0 - len(errors) * 0.3)

    def evaluate(self, candidate, baseline):
        base = baseline.get("score", 0.0) if isinstance(baseline, dict) else 0.0
        tension = abs(candidate.mutation_rate - (1 - candidate.selection_pressure))
        coherence = max(0, 1.0 - tension)
        balance = 1.0 - abs(candidate.diversity_weight - 0.5)
        score = coherence * 0.5 + balance * 0.3 + candidate.exploration_bonus * 0.4
        return EvaluationResult(score, improved=score > base)
