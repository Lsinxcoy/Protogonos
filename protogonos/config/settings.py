"""Protogonos config."""
from __future__ import annotations
from pathlib import Path
from typing import Any, Dict

class ProtogonosConfig:
    def __init__(self):
        self.project_name = "Protogonos"
        self.version = "1.0.0"
        self.data_dir = Path("Z:/Protogonos/data")
        self.logs_dir = Path("Z:/Protogonos/logs")
        self.minerva_dir = Path("Z:/Protogonos/data/minerva")
        self.embedding_model = "bge-m3"
        self.embedding_dim = 1024
        self.vector_backend = "sqlite-vec"
        self.llm_provider = "openrouter"
        self.llm_model = "qwen/qwen3-235b-a22b:free"
        self.llm_max_tokens = 8192
        self.llm_temperature = 0.1
        self.max_iterations = 1000
        self.population_size = 50
        self.mutation_rate = 0.1
        self.selection_pressure = 0.7
        self.max_active_goals = 10
        self.safety_enabled = True
        self.circuit_breaker_threshold = 5
        self.circuit_breaker_timeout = 60
        self._ensure_dirs()

    def _ensure_dirs(self):
        for d in [self.data_dir, self.logs_dir, self.minerva_dir,
                  self.minerva_dir / "vectors", self.minerva_dir / "cold",
                  self.minerva_dir / "logs"]:
            d.mkdir(parents=True, exist_ok=True)

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key, default)

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if not k.startswith("_")}

_config = None

def load_config() -> ProtogonosConfig:
    global _config
    if _config is None:
        _config = ProtogonosConfig()
    return _config

def get_config() -> ProtogonosConfig:
    return load_config()
