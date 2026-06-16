"""Pool - Sandbox evaluation of variants."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict
from .base import BaseOrgan, OrganContext, OrganState, Tool

@dataclass
class FitnessResult:
    variant_id: str; fitness_score: float; syntax_valid: bool
    has_docstring: bool; has_type_hints: bool; loc_in_range: bool; complexity_ok: bool
    details: Dict = field(default_factory=dict)

def evaluate_fitness(code: str) -> dict:
    if not code: return {"score": 0.0, "syntax_valid": False}
    lines = code.split("\n"); loc = len(lines)
    syntax_valid = True
    try: compile(code, "<string>", "exec")
    except SyntaxError: syntax_valid = False
    has_doc = any("\"\"\"" in l or "'''" in l for l in lines)
    has_types = any(":" in l and "->" in l for l in lines)
    loc_ok = 5 < loc < 200; complexity_ok = loc < 500
    score = 0.0
    if syntax_valid: score += 0.25
    if has_doc: score += 0.20
    if has_types: score += 0.20
    if loc_ok: score += 0.15
    if complexity_ok: score += 0.20
    return {"score": round(min(1.0, score), 4), "syntax_valid": syntax_valid,
            "has_docstring": has_doc, "has_type_hints": has_types,
            "loc_in_range": loc_ok, "complexity_ok": complexity_ok}

class Pool(BaseOrgan):
    name = "pool"; description = "Sandbox evaluation of variants"
    SYSTEM_PROMPT = "You are Pool. Evaluate fitness: syntax, docstrings, types, LOC, complexity."
    def system_prompt(self): return self.SYSTEM_PROMPT
    def tools(self): return [Tool("evaluate_fitness", "Evaluate code fitness", evaluate_fitness)]
    async def process(self, ctx: OrganContext) -> OrganContext:
        self.log.info("process started", run_id=ctx.run_id)
        ctx.state = OrganState.RUNNING
        variants = ctx.retrieve("variants", [])
        results = []
        for v in variants:
            code = v.code; vid = v.variant_id
            fitness = evaluate_fitness(code)
            results.append(FitnessResult(variant_id=vid, fitness_score=fitness["score"],
                syntax_valid=fitness["syntax_valid"], has_docstring=fitness["has_docstring"],
                has_type_hints=fitness["has_type_hints"], loc_in_range=fitness["loc_in_range"],
                complexity_ok=fitness["complexity_ok"], details=fitness))
            v.estimated_fitness = fitness["score"]
        ctx.store("fitness_results", results)
        ctx.store("fitness_scores", {r.variant_id: r.fitness_score for r in results})
        ctx.record("pool.complete", evaluated=len(results),
                   avg_fitness=sum(r.fitness_score for r in results)/max(len(results),1))
        return ctx
