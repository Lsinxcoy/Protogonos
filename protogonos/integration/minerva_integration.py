"""Deep Minerva integration for evolution records."""
from __future__ import annotations
import time, json
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

@dataclass
class EvolutionRecord:
    record_id: str; layer_id: int; layer_name: str; direction: str
    mutation_type: str; input_state: Dict; output_state: Dict
    success: bool; score: float; fitness_improvement: float
    generations: int; timestamp: float; metadata: Dict
    def to_dict(self) -> Dict: return self.__dict__.copy()

class ProtogonosMinervaIntegration:
    def __init__(self):
        self._store = None; self._search = None; self._event_bus = None
        self._records: List[EvolutionRecord] = []

    def connect(self) -> bool:
        try:
            from ..minerva import get_store, get_hybrid_search, get_event_bus
            self._store = get_store(); self._search = get_hybrid_search()
            self._event_bus = get_event_bus(); return True
        except Exception: return False

    def record_evolution_step(self, layer_id: int, direction: str, mutation_type: str,
                               input_state: Dict, output_state: Dict, success: bool,
                               score: float, fitness_improvement: float,
                               generations: int, metadata: Dict = None) -> str:
        record = EvolutionRecord(record_id=f"evo_{int(time.time() * 1000)}",
            layer_id=layer_id, layer_name=f"L{layer_id}", direction=direction,
            mutation_type=mutation_type, input_state=input_state, output_state=output_state,
            success=success, score=score, fitness_improvement=fitness_improvement,
            generations=generations, timestamp=time.time(), metadata=metadata or {})
        self._records.append(record)

        if self._store:
            try:
                from ..minerva import create_episode_node
                content = json.dumps(record.to_dict(), default=str)
                node = create_episode_node(content=content, agent_id="protogonos",
                    tags=["evolution", f"layer_{layer_id}", direction, "success" if success else "failure"])
                self._store.add_memory(node); return node.id if hasattr(node, "id") else record.record_id
            except Exception: pass
        return record.record_id

    def search_evolution_history(self, query: str, layer_id: Optional[int] = None,
                                  direction: Optional[str] = None, success_only: Optional[bool] = None,
                                  k: int = 20) -> List[Dict]:
        if not self._search: return []
        try:
            results = self._search.search(query, top_k=k * 3)
            filtered = []
            for r in results:
                tags = getattr(r, "tags", [])
                match = True
                if layer_id is not None and f"layer_{layer_id}" not in tags: match = False
                if direction and direction not in tags: match = False
                if success_only is not None:
                    if success_only and "success" not in tags: match = False
                    if not success_only and "failure" not in tags: match = False
                if match:
                    filtered.append({"content": getattr(r, 'payload', '').content[:200] if hasattr(getattr(r, 'payload', ''), 'content') else str(r)[:200],
                                     "importance": getattr(r, 'importance', 0), "confidence": getattr(r, 'confidence', 0)})
            return filtered[:k]
        except Exception: return []

    def get_success_patterns(self, layer_id: int, k: int = 20) -> List[Dict]:
        return self.search_evolution_history("success", layer_id=layer_id, success_only=True, k=k)

    def get_failure_patterns(self, layer_id: int, k: int = 20) -> List[Dict]:
        return self.search_evolution_history("failure", layer_id=layer_id, success_only=False, k=k)

    def get_layer_evolution_stats(self, layer_id: int) -> Dict:
        s = self.get_success_patterns(layer_id); f = self.get_failure_patterns(layer_id)
        return {"layer_id": layer_id, "layer_name": f"L{layer_id}",
                "success_count": len(s), "failure_count": len(f),
                "success_rate": len(s) / max(len(s) + len(f), 1)}

    def get_cross_layer_insights(self) -> List[Dict]:
        insights = []
        for lid in range(12):
            stats = self.get_layer_evolution_stats(lid)
            if stats["success_count"] > 0:
                insights.append({"layer_id": lid,
                    "insight": f"Layer {stats['layer_name']}: {stats['success_rate']*100:.0f}% success rate"})
        return insights
