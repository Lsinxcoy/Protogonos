"""Minerva Adapter - Dual-track memory bridge."""
from __future__ import annotations
from typing import Any, Dict, List, Optional

class MinervaAdapter:
    def __init__(self):
        self._store = None; self._search = None; self._event_bus = None

    def connect(self) -> bool:
        try:
            from ..minerva import get_store, get_hybrid_search, get_event_bus
            self._store = get_store(); self._search = get_hybrid_search()
            self._event_bus = get_event_bus(); return True
        except Exception: return False

    def is_connected(self) -> bool: return self._store is not None

    def store_evolution_record(self, record: Dict[str, Any]) -> Optional[str]:
        if not self._store: return None
        try:
            from ..minerva import create_episode_node
            node = create_episode_node(content=str(record), agent_id="protogonos",
                tags=["evolution", f"layer_{record.get('layer_id', 0)}"])
            self._store.add_memory(node); return node.id
        except Exception: return None

    def search_evolution_history(self, query: str, layer_id: Optional[int] = None,
                                  k: int = 20) -> List[Dict]:
        if not self._search: return []
        try:
            results = self._search.search(query, top_k=k)
            return [{"content": r.payload.content[:200] if hasattr(r, 'payload') else str(r)[:200],
                     "importance": getattr(r, 'importance', 0), "confidence": getattr(r, 'confidence', 0)}
                    for r in results]
        except Exception: return []

    def get_stats(self) -> Dict:
        if not self._store: return {"connected": False}
        try: return {"connected": True, "store_type": type(self._store).__name__}
        except Exception: return {"connected": True, "error": "stats unavailable"}
