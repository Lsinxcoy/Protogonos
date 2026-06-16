"""Evolution Layer base class."""
from __future__ import annotations
import hashlib, json, time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

class LayerState(Enum):
    IDLE = "idle"; MUTATING = "mutating"; VALIDATING = "validating"
    EVALUATING = "evaluating"; STABLE = "stable"

@dataclass
class MutationResult:
    success: bool; payload: Any; delta: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

@dataclass
class ValidationResult:
    valid: bool; errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list); score: float = 0.0

@dataclass
class EvaluationResult:
    score: float; metrics: Dict[str, float] = field(default_factory=dict)
    rationale: str = ""; improved: bool = False

class EvolutionLayer(ABC):
    def __init__(self, layer_id: int, name: str, config=None):
        self.layer_id = layer_id; self.name = name; self.config = config or {}
        self.state = LayerState.IDLE; self.history: List[Dict] = []
        self._best_score = 0.0; self._iteration = 0; self._hash = ""
    def compute_hash(self, data: Any) -> str:
        self._hash = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:16]
        return self._hash
    @abstractmethod
    def mutate(self, state: Dict[str, Any]) -> MutationResult: ...
    @abstractmethod
    def validate(self, candidate: Any) -> ValidationResult: ...
    @abstractmethod
    def evaluate(self, candidate: Any, baseline: Any) -> EvaluationResult: ...
    def step(self, state: Dict[str, Any]) -> Dict[str, Any]:
        self._iteration += 1; self.state = LayerState.MUTATING
        mutation = self.mutate(state)
        if not mutation.success: self.state = LayerState.IDLE; return state
        self.state = LayerState.VALIDATING; validation = self.validate(mutation.payload)
        if not validation.valid: self.state = LayerState.IDLE; return state
        self.state = LayerState.EVALUATING; baseline = state.get("best", state)
        evaluation = self.evaluate(mutation.payload, baseline)
        if evaluation.improved and evaluation.score > self._best_score:
            self._best_score = evaluation.score; state["best"] = mutation.payload; state["score"] = evaluation.score
        self.history.append({"iteration": self._iteration, "delta": mutation.delta,
                           "score": evaluation.score, "improved": evaluation.improved})
        self.state = LayerState.STABLE; return state
    def get_stats(self):
        improvements = sum(1 for h in self.history if h["improved"])
        return {"layer": self.name, "iterations": self._iteration, "best_score": self._best_score,
                "improvements": improvements, "improvement_rate": improvements / max(self._iteration, 1)}
    def reset(self):
        self.state = LayerState.IDLE; self.history.clear(); self._best_score = 0.0; self._iteration = 0
