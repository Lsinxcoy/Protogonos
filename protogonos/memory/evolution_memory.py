"""3-tier Evolution Memory."""
from __future__ import annotations
import time, json
from enum import Enum
from typing import Any, Optional, Dict, List
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

class MemoryTier(Enum):
    SHORT_TERM = "short_term"
    MEDIUM_TERM = "medium_term"
    LONG_TERM = "long_term"

@dataclass
class MemoryEntry:
    key: str; value: Any; tier: MemoryTier
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0; importance: float = 0.5
    metadata: dict = field(default_factory=dict)

class EvolutionMemory:
    def __init__(self, short_term_capacity=100, medium_term_capacity=1000,
                 long_term_capacity=10000, promotion_threshold=0.7, demotion_threshold=0.3):
        self.short_term_capacity = short_term_capacity
        self.medium_term_capacity = medium_term_capacity
        self.long_term_capacity = long_term_capacity
        self.promotion_threshold = promotion_threshold
        self.demotion_threshold = demotion_threshold
        self._memories: Dict[MemoryTier, Dict[str, MemoryEntry]] = {
            MemoryTier.SHORT_TERM: {}, MemoryTier.MEDIUM_TERM: {}, MemoryTier.LONG_TERM: {},
        }
        self._access_history: deque = deque(maxlen=10000)
        self._persistence_path: Optional[Path] = None

    def set_persistence_path(self, path: str):
        self._persistence_path = Path(path)
        self._persistence_path.mkdir(parents=True, exist_ok=True)

    def store(self, key: str, value: Any, tier: MemoryTier = MemoryTier.SHORT_TERM,
              importance: float = 0.5, metadata: Optional[dict] = None):
        self._memories[tier][key] = MemoryEntry(key=key, value=value, tier=tier,
                                                importance=importance, metadata=metadata or {})
        self._enforce_capacity(tier)

    def retrieve(self, key: str) -> Optional[Any]:
        for tier in MemoryTier:
            if key in self._memories[tier]:
                entry = self._memories[tier][key]
                entry.last_accessed = time.time()
                entry.access_count += 1
                self._access_history.append(key)
                return entry.value
        return None

    def exists(self, key: str) -> bool:
        return any(key in self._memories[tier] for tier in MemoryTier)

    def exists_in_tier(self, key: str, tier: MemoryTier) -> bool:
        return key in self._memories[tier]

    def delete(self, key: str) -> bool:
        for tier in MemoryTier:
            if key in self._memories[tier]:
                del self._memories[tier][key]; return True
        return False

    def search(self, query: str, max_results: int = 10) -> List[Dict]:
        results = []; q = query.lower()
        for tier in MemoryTier:
            for key, entry in self._memories[tier].items():
                score = (0.5 if q in key.lower() else 0) + \
                        (0.3 if q in str(entry.value).lower() else 0) + \
                        entry.importance * 0.2
                if score > 0:
                    results.append({"key": key, "tier": tier.value, "score": score,
                                   "importance": entry.importance})
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:max_results]

    def promote(self, key: str) -> bool:
        for src, dst in [(MemoryTier.SHORT_TERM, MemoryTier.MEDIUM_TERM),
                        (MemoryTier.MEDIUM_TERM, MemoryTier.LONG_TERM)]:
            if key in self._memories[src]:
                if len(self._memories[dst]) < getattr(self, f"{dst.value}_capacity"):
                    e = self._memories[src].pop(key); e.tier = dst
                    self._memories[dst][key] = e; return True
        return False

    def demote(self, key: str) -> bool:
        for src, dst in [(MemoryTier.LONG_TERM, MemoryTier.MEDIUM_TERM),
                        (MemoryTier.MEDIUM_TERM, MemoryTier.SHORT_TERM)]:
            if key in self._memories[src]:
                if len(self._memories[dst]) < getattr(self, f"{dst.value}_capacity"):
                    e = self._memories[src].pop(key); e.tier = dst
                    self._memories[dst][key] = e; return True
        return False

    def auto_manage(self):
        now = time.time()
        for key, entry in list(self._memories[MemoryTier.SHORT_TERM].items()):
            if now - entry.last_accessed > 3600 and entry.importance > self.promotion_threshold:
                self.promote(key)
            elif entry.importance < self.demotion_threshold:
                self.delete(key)
        for key, entry in list(self._memories[MemoryTier.MEDIUM_TERM].items()):
            if now - entry.last_accessed > 86400 and entry.importance > self.promotion_threshold:
                self.promote(key)
            elif now - entry.last_accessed > 604800: self.delete(key)
        for key, entry in list(self._memories[MemoryTier.LONG_TERM].items()):
            if entry.importance < self.demotion_threshold: self.demote(key)

    def _enforce_capacity(self, tier: MemoryTier):
        cap = getattr(self, f"{tier.value}_capacity")
        while len(self._memories[tier]) > cap:
            oldest = min(self._memories[tier].keys(),
                        key=lambda k: self._memories[tier][k].last_accessed)
            del self._memories[tier][oldest]

    def get_stats(self) -> Dict:
        stats = {}
        for tier in MemoryTier:
            entries = self._memories[tier]; n = len(entries)
            stats[tier.value] = {"count": n,
                "capacity": getattr(self, f"{tier.value}_capacity"),
                "avg_importance": sum(e.importance for e in entries.values())/n if n else 0,
                "avg_access": sum(e.access_count for e in entries.values())/n if n else 0}
        return stats

    def save(self):
        if not self._persistence_path: return
        data = {}
        for tier in MemoryTier:
            data[tier.value] = {k: {"value": e.value, "importance": e.importance,
                "access_count": e.access_count, "created_at": e.created_at,
                "last_accessed": e.last_accessed, "metadata": e.metadata}
                for k, e in self._memories[tier].items()}
        with open(self._persistence_path / "memory.json", "w") as f: json.dump(data, f, indent=2)

    def load(self):
        if not self._persistence_path: return
        filepath = self._persistence_path / "memory.json"
        if not filepath.exists(): return
        with open(filepath, "r") as f: data = json.load(f)
        for tier_name, entries in data.items():
            tier = MemoryTier(tier_name)
            for key, ed in entries.items():
                self._memories[tier][key] = MemoryEntry(key=key, value=ed["value"], tier=tier,
                    importance=ed.get("importance", 0.5), access_count=ed.get("access_count", 0),
                    created_at=ed.get("created_at", time.time()),
                    last_accessed=ed.get("last_accessed", time.time()),
                    metadata=ed.get("metadata", {}))
