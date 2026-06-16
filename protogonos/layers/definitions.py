"""12 Layer definitions."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List

@dataclass
class LayerDefinition:
    id: int; name: str; description: str; default_params: Dict[str, Any] = field(default_factory=dict)

LAYER_DEFINITIONS = [
    LayerDefinition(0, "meta_params", "Meta-parameter evolution", {"param_space": 100}),
    LayerDefinition(1, "strategy", "Strategy evolution", {"strategy_types": ["conservative","balanced","aggressive","adaptive"]}),
    LayerDefinition(2, "skill", "Skill acquisition", {"skill_categories": ["technical","creative","social"]}),
    LayerDefinition(3, "config", "Configuration evolution", {"config_dimensions": ["performance","reliability","scalability"]}),
    LayerDefinition(4, "code", "Code generation/evolution", {"code_languages": ["python","javascript","rust"]}),
    LayerDefinition(5, "memory", "Memory management evolution", {"memory_types": ["episodic","semantic","procedural"]}),
    LayerDefinition(6, "communication", "Protocol evolution", {"protocol_types": ["sync","async","broadcast"]}),
    LayerDefinition(7, "perception", "Perception evolution", {"sensor_modalities": ["visual","auditory","textual"]}),
    LayerDefinition(8, "reasoning", "Reasoning evolution", {"reasoning_modes": ["deductive","inductive","abductive"]}),
    LayerDefinition(9, "learning", "ML evolution", {"learning_algorithms": ["gradient","evolutionary","bayesian"]}),
    LayerDefinition(10, "adaptation", "Adaptation/resilience", {"adaptation_rate": 0.2}),
    LayerDefinition(11, "integration", "Integration/orchestration", {"integration_protocols": ["REST","gRPC","message_queue"]}),
]

def get_layer_def(layer_id: int) -> LayerDefinition:
    return next((l for l in LAYER_DEFINITIONS if l.id == layer_id), LAYER_DEFINITIONS[0])

def get_all_layer_defs() -> List[LayerDefinition]:
    return list(LAYER_DEFINITIONS)
