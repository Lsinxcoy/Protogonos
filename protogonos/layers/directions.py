"""3 Direction definitions."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List

@dataclass
class DirectionDefinition:
    id: int; name: str; description: str; target_layers: List[int]; strategies: List[str]
    budget: float = 0.33; priority: str = "medium"; target_improvement: float = 0.15

DIRECTIONS = {
    "performance": DirectionDefinition(0, "performance", "Optimize performance",
        [0,1,2,3,4], ["speed_optimization","resource_efficiency","parallel_processing"], 0.30, "high", 0.15),
    "capability": DirectionDefinition(1, "capability", "Expand capabilities",
        [5,6,7,8,9], ["feature_expansion","skill_acquisition","knowledge_integration"], 0.40, "medium", 0.20),
    "robustness": DirectionDefinition(2, "robustness", "Improve resilience",
        [10,11,0,1,2], ["error_handling","redundancy","graceful_degradation"], 0.20, "high", 0.10),
}

def get_direction(name: str) -> DirectionDefinition:
    return DIRECTIONS.get(name, DIRECTIONS["performance"])

def get_all_directions():
    return list(DIRECTIONS.values())
