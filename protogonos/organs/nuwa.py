"""Nuwa (女娲) - Genome to Candidate patches."""
from __future__ import annotations
import uuid, time
from dataclasses import dataclass, field
from typing import List, Dict
from .base import BaseOrgan, OrganContext, OrganState, Tool

@dataclass
class Candidate:
    candidate_id: str; description: str; patch: str
    target_fragment: str; estimated_delta: float; confidence: float
    triggers: List[str] = field(default_factory=list)
    def to_dict(self): return self.__dict__

def tool_estimate_delta(desc: str) -> float:
    boost = ["optimize", "cache", "refactor", "simplify", "deduplicate", "add_types", "add_docs"]
    penalty = ["hack", "workaround", "temporary", "todo", "fixme"]
    score = sum(0.05 for kw in boost if kw in desc.lower()) - sum(0.08 for kw in penalty if kw in desc.lower())
    return round(max(-0.5, min(0.5, score)), 4)

class Nuwa(BaseOrgan):
    name = "nuwa"; description = "Genome to Candidate patches"
    SYSTEM_PROMPT = "You are Nuwa. Prioritize: high_risk > low_quality > high_complexity."
    def system_prompt(self): return self.SYSTEM_PROMPT
    def tools(self):
        return [Tool("rank", "Rank candidates", lambda j: "[]"),
                Tool("estimate_delta", "Estimate delta", tool_estimate_delta)]
    async def process(self, ctx: OrganContext) -> OrganContext:
        self.log.info("process started", run_id=ctx.run_id)
        ctx.state = OrganState.RUNNING
        genome = ctx.retrieve("genome_dict", {})
        fragments = genome.get("fragments", [])
        if not fragments:
            fragments = [{"fragment_id": "frag-1", "features": {"risk": 0.5, "quality": 0.3, "complexity": 0.7}}]
        candidates = []
        cid_prefix = f"cand-{ctx.run_id}"
        for frag in fragments:
            feat = frag.get("features", {}); risk = feat.get("risk", 0.0)
            quality = feat.get("quality", 0.5); complexity = feat.get("complexity", 0.5)
            fid = frag.get("fragment_id", "unknown")
            if risk > 0.3:
                candidates.append(Candidate(f"{cid_prefix}-{uuid.uuid4().hex[:6]}",
                    f"Reduce risk in {fid}", f"# safe alternative for {fid}",
                    fid, tool_estimate_delta("optimize security"), 0.7, ["high_risk"]))
            if complexity > 0.6:
                candidates.append(Candidate(f"{cid_prefix}-{uuid.uuid4().hex[:6]}",
                    f"Simplify {fid}", f"# refactored {fid}",
                    fid, tool_estimate_delta("refactor simplify"), 0.6, ["high_complexity"]))
            if quality < 0.5:
                candidates.append(Candidate(f"{cid_prefix}-{uuid.uuid4().hex[:6]}",
                    f"Add types/docs to {fid}", f"# improved {fid}",
                    fid, tool_estimate_delta("add_types add_docs"), 0.5, ["low_quality"]))
        candidates.sort(key=lambda c: c.estimated_delta * c.confidence, reverse=True)
        ctx.store("candidates", candidates[:5])
        ctx.record("nuwa.complete", candidate_count=len(candidates[:5]))
        return ctx
