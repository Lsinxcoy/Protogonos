"""Darwin - Candidates to Variants."""
from __future__ import annotations
import random, uuid, time
from dataclasses import dataclass, field
from typing import List
from .base import BaseOrgan, OrganContext, OrganState, Tool

@dataclass
class Variant:
    variant_id: str; candidate_ids: List[str]; operators: List[str]
    code: str; estimated_fitness: float; generation: int
    def to_dict(self): return self.__dict__

class Mutator:
    @staticmethod
    def crossover(a: str, b: str) -> str:
        return a[:len(a)//2] + b[len(b)//2:]
    @staticmethod
    def point_mutation(code: str) -> str:
        if not code: return code
        idx = random.randrange(len(code))
        return code[:idx] + chr(ord(code[idx]) ^ 1) + code[idx+1:]
    @staticmethod
    def deletion(code: str, length: int = 1) -> str:
        if len(code) <= length: return code
        idx = random.randrange(len(code) - length)
        return code[:idx] + code[idx+length:]
    @staticmethod
    def insertion(code: str, snippet: str = "# mutation\n") -> str:
        idx = random.randrange(len(code) + 1)
        return code[:idx] + snippet + code[idx:]
    @staticmethod
    def duplication(code: str) -> str:
        lines = code.splitlines(keepends=True)
        if not lines: return code
        idx = random.randrange(len(lines))
        return "".join(lines[:idx] + [lines[idx]] + lines[idx:])

def tool_mutate(code: str, op: str) -> str:
    m = Mutator()
    return {"crossover": lambda: m.crossover(code, code[::-1]),
            "point_mutation": lambda: m.point_mutation(code),
            "deletion": lambda: m.deletion(code),
            "insertion": lambda: m.insertion(code),
            "duplication": lambda: m.duplication(code)}.get(op, lambda: code)()

class Darwin(BaseOrgan):
    name = "darwin"; description = "Candidates to Variants"
    SYSTEM_PROMPT = "You are Darwin. Operators: crossover, point_mutation, deletion, insertion, duplication."
    OPERATORS = ["crossover", "point_mutation", "deletion", "insertion", "duplication"]
    def system_prompt(self): return self.SYSTEM_PROMPT
    def tools(self): return [Tool("mutate", "Apply operator", tool_mutate)]
    async def process(self, ctx: OrganContext) -> OrganContext:
        self.log.info("process started", run_id=ctx.run_id)
        ctx.state = OrganState.RUNNING
        candidates = ctx.retrieve("candidates", [])
        if not candidates: ctx.store("variants", []); return ctx
        parent_codes = [c.patch for c in candidates[:4]]
        parent_ids = [c.candidate_id for c in candidates[:4]]
        gen = ctx.retrieve("generation", 0) + 1; variants = []
        for i, code in enumerate(parent_codes):
            if not code: continue
            op = random.choice(["point_mutation", "deletion", "duplication"])
            mutated = tool_mutate(code, op)
            variants.append(Variant(f"var-{ctx.run_id}-{uuid.uuid4().hex[:6]}",
                [parent_ids[i]] if i < len(parent_ids) else [], [op],
                mutated, self._estimate_fitness(mutated), gen))
        if len(parent_codes) >= 2 and parent_codes[0] and parent_codes[1]:
            crossed = Mutator().crossover(parent_codes[0], parent_codes[1])
            variants.append(Variant(f"var-{ctx.run_id}-{uuid.uuid4().hex[:6]}",
                parent_ids[:2], ["crossover"], crossed,
                self._estimate_fitness(crossed), gen))
        if parent_codes:
            code = parent_codes[0]
            for op in random.sample(self.OPERATORS[:3], 2): code = tool_mutate(code, op)
            variants.append(Variant(f"var-{ctx.run_id}-{uuid.uuid4().hex[:6]}",
                [parent_ids[0]] if parent_ids else [], ["point_mutation", "insertion"],
                code, self._estimate_fitness(code), gen))
        variants.sort(key=lambda v: v.estimated_fitness, reverse=True)
        ctx.store("variants", variants[:8])
        ctx.record("darwin.complete", variant_count=len(variants[:8]))
        return ctx
    @staticmethod
    def _estimate_fitness(code: str) -> float:
        if not code: return 0.0
        lines = code.splitlines(); loc = len(lines)
        has_doc = any("\"\"\"" in l or "'''" in l for l in lines)
        has_types = any(":" in l and "->" in l for l in lines)
        fitness = 0.3 + (0.2 if has_doc else 0) + (0.2 if has_types else 0)
        if 10 < loc < 100: fitness += 0.15
        fitness += 0.15 * ((hash(code) % 100) / 100)
        return round(min(1.0, fitness), 4)
