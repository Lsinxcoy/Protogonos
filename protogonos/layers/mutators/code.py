"""Code Mutator with real transformation operators."""
import random, re
from ...layers.base import EvolutionLayer, MutationResult, ValidationResult, EvaluationResult

class CodeMutator(EvolutionLayer):
    def __init__(self, config=None):
        super().__init__(layer_id=4, name="Code", config=config)
        self._operators = ["refactor", "optimize", "simplify", "add_types"]

    def mutate(self, state):
        code = state.get("code", "")
        if not code: return MutationResult(False, "", 0.0)
        op = random.choice(self._operators)
        mutated, delta = self._apply(code, op)
        self.compute_hash(mutated)
        return MutationResult(True, mutated, delta, {"operator": op})

    def _apply(self, code, op):
        if op == "refactor":
            m = re.search(r"\b(\d+\.\d+)\b", code)
            if m: return code.replace(m.group(1), f"CONST_{m.group(1).replace('.', '_')}", 1), 0.15
            return code, 0.0
        elif op == "optimize":
            pat = r"for\s+(\w+)\s+in\s+(.+?):\s*\n\s*(\w+)\.append\((.+)\)"
            m = re.search(pat, code, re.MULTILINE)
            if m:
                var, iterable, lst, expr = m.groups()
                return code[:m.start()] + f"{lst} = [{expr} for {var} in {iterable}]" + code[m.end():], 0.2
            return code, 0.0
        elif op == "simplify":
            code = re.sub(r"if\s+True:\s*\n(\s+)", r"\1", code); return code, 0.1
        elif op == "add_types":
            m = re.search(r"def\s+(\w+)\(([^)]*)\)(\s*->.*)?:", code)
            if m and "->" not in m.group(0): return code[:m.start()] + m.group(0).rstrip(":") + " -> object:" + code[m.end():], 0.1
            return code, 0.0
        return code, 0.0

    def validate(self, candidate):
        if not isinstance(candidate, str): return ValidationResult(False, ["Must be string"])
        try: compile(candidate, "<string>", "exec"); return ValidationResult(True, score=1.0)
        except SyntaxError as e: return ValidationResult(False, [f"Syntax: {e}"])

    def evaluate(self, candidate, baseline):
        base = baseline.get("score", 0.5) if isinstance(baseline, dict) else 0.5
        lines = candidate.split("\n"); score = 0.3
        if any("\"\"\"" in l or "'''" in l for l in lines): score += 0.2
        if any(":" in l and "->" in l for l in lines): score += 0.2
        if 5 < len(lines) < 200: score += 0.15
        score += 0.15 * ((hash(candidate) % 100) / 100)
        return EvaluationResult(min(1.0, score), improved=min(1.0, score) > base)
