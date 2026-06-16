"""Layer Registry singleton."""
from __future__ import annotations
from typing import Dict, List, Optional
from .base import EvolutionLayer

class LayerRegistry:
    _instance = None; _initialized = False
    def __new__(cls):
        if cls._instance is None: cls._instance = super().__new__(cls)
        return cls._instance
    def __init__(self):
        if not LayerRegistry._initialized:
            self._layers: Dict[int, EvolutionLayer] = {}; LayerRegistry._initialized = True
    def register(self, layer: EvolutionLayer): self._layers[layer.layer_id] = layer
    def get(self, layer_id: int): return self._layers.get(layer_id)
    def get_all(self): return list(self._layers.values())
    def get_by_direction(self, direction: str):
        from .directions import get_direction
        d = get_direction(direction)
        if not d: return []
        return [self._layers[lid] for lid in d.target_layers if lid in self._layers]
    def clear(self): self._layers.clear()
    def __len__(self): return len(self._layers)
    def __contains__(self, layer_id: int): return layer_id in self._layers
