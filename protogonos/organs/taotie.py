"""Taotie (饕餮) - Code to Genome extraction."""
from __future__ import annotations
import re, time, uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List
from .base import BaseOrgan, OrganContext, OrganState, Tool

@dataclass
class CodeFragment:
    fragment_id: str; file_path: str; language: str
    unit_type: str; name: str; content: str
    start_line: int; end_line: int
    features: Dict[str, float] = field(default_factory=dict)

@dataclass
class Genome:
    genome_id: str; generation: int
    fragments: List[CodeFragment]
    overall_fitness: float = 0.5

def extract_features(code: str, lang: str) -> Dict[str, float]:
    lines = code.split("\n"); loc = len(lines)
    complexity = min(1.0, loc / 100.0)
    has_doc = any("\"\"\"" in l or "'''" in l for l in lines)
    has_types = any(":" in l and "->" in l for l in lines)
    quality = 0.3 + (0.3 if has_doc else 0) + (0.2 if has_types else 0)
    risk = sum(0.15 for p in ["eval(", "exec(", "os.system", "subprocess", "__import__"] if p in code)
    novelty = 0.5 + (hash(code) % 100) / 200.0
    return {"complexity": min(1.0, complexity), "quality": min(1.0, quality),
            "risk": min(1.0, risk), "novelty": min(1.0, novelty)}

def parse_python(code: str) -> List[Dict]:
    results = []; lines = code.split("\n"); i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^\s*(?:async\s+)?def\s+(\w+)\(", line)
        if m:
            name = m.group(1); start = i; indent = len(line) - len(line.lstrip())
            j = i + 1
            while j < len(lines):
                if lines[j].strip() == "": j += 1; continue
                if len(lines[j]) - len(lines[j].lstrip()) <= indent and lines[j].strip(): break
                j += 1
            end = max(i, j - 1)
            results.append({"name": name, "type": "function", "start": start,
                           "end": end, "content": "\n".join(lines[start:end+1])})
            i = end + 1
        else: i += 1
    return results

class Taotie(BaseOrgan):
    name = "taotie"; description = "Code to Genome extraction"
    SYSTEM_PROMPT = "You are Taotie, the genome extraction organ."
    def __init__(self, env=None):
        super().__init__(env)
    def system_prompt(self): return self.SYSTEM_PROMPT
    def tools(self): return [Tool("analyze", "Extract features", lambda c, l: "{}")]
    def _parse_any(self, code: str, lang: str) -> List[Dict]:
        if lang == "python": return parse_python(code)
        lines = code.split("\n")
        return [{"name": f"unit_{i}", "type": "function", "start": i,
                 "end": min(i+20, len(lines)-1),
                 "content": "\n".join(lines[i:min(i+20, len(lines)-1)])}
                 for i in range(0, len(lines), 20)]
    async def process(self, ctx: OrganContext) -> OrganContext:
        self.log.info("process started", run_id=ctx.run_id)
        ctx.state = OrganState.RUNNING
        code = ctx.retrieve("code", ""); lang = ctx.retrieve("language", "python")
        if not code: ctx.errors.append("No code"); ctx.state = OrganState.FAILED; return ctx
        units = self._parse_any(code, lang)
        fragments = []
        for i, u in enumerate(units):
            feat = extract_features(u["content"], lang)
            fragments.append(CodeFragment(
                fragment_id=f"frag-{ctx.run_id}-{i:04d}",
                file_path=ctx.retrieve("file_path", "<unknown>"),
                language=lang, unit_type=u["type"], name=u["name"],
                content=u["content"], start_line=u["start"], end_line=u["end"], features=feat))
        fragments.sort(key=lambda f: f.features.get("risk", 0), reverse=True)
        genome = Genome(genome_id=f"gen-{ctx.run_id}", generation=ctx.retrieve("generation", 0),
                       fragments=fragments,
                       overall_fitness=sum(f.features.get("quality", 0.5) for f in fragments) / max(len(fragments), 1))
        ctx.store("genome", genome)
        ctx.store("genome_dict", {"genome_id": genome.genome_id, "generation": genome.generation,
            "fragments": [{"fragment_id": f.fragment_id, "file_path": f.file_path,
                          "language": f.language, "unit_type": f.unit_type, "name": f.name,
                          "features": f.features} for f in genome.fragments],
            "overall_fitness": genome.overall_fitness})
        ctx.record("taotie.complete", fragment_count=len(fragments))
        return ctx

from dataclasses import dataclass, field
@dataclass
class CodeFragment:
    fragment_id: str; file_path: str; language: str
    unit_type: str; name: str; content: str
    start_line: int; end_line: int
    features: Dict[str, float] = field(default_factory=dict)

@dataclass
class Genome:
    genome_id: str; generation: int
    fragments: List[CodeFragment]
    overall_fitness: float = 0.5
