"""Guard - Safety review with circuit breaker."""
from __future__ import annotations
import re, time, json
from dataclasses import dataclass, field
from enum import Enum
from typing import List
from .base import BaseOrgan, OrganContext, OrganState, Tool

class ThreatLevel(Enum):
    LOW = "low"; MEDIUM = "medium"; HIGH = "high"; CRITICAL = "critical"

class CircuitState(Enum):
    CLOSED = "closed"; OPEN = "open"; HALF_OPEN = "half_open"

@dataclass
class SafetyResult:
    variant_id: str; safe: bool; threat_level: ThreatLevel
    violations: List[str]; blocked_patterns: List[str]; score: float

FORBIDDEN = [
    (r"os\.system\s*\(", "os.system"),
    (r"subprocess\.(call|run|Popen)\s*\(", "subprocess"),
    (r"eval\s*\(", "eval"), (r"exec\s*\(", "exec"),
    (r"__import__\s*\(", "dynamic import"), (r"import\s+ctypes", "ctypes"),
    (r"compile\s*\(", "compile"), (r"globals\s*\(\)", "globals"),
    (r"locals\s*\(\)", "locals"), (r"rm\s+-rf", "rm -rf"),
]

class CircuitBreaker:
    def __init__(self, threshold: int = 5, timeout: int = 60):
        self.threshold = threshold; self.timeout = timeout
        self.state = CircuitState.CLOSED; self.failure_count = 0; self.last_failure = 0.0
    def record_failure(self):
        self.failure_count += 1; self.last_failure = time.time()
        if self.failure_count >= self.threshold: self.state = CircuitState.OPEN
    def record_success(self):
        self.failure_count = 0; self.state = CircuitState.CLOSED
    def can_execute(self) -> bool:
        if self.state == CircuitState.CLOSED: return True
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure > self.timeout:
                self.state = CircuitState.HALF_OPEN; return True
            return False
        return True

def tool_check_safety(code: str) -> str:
    violations = []; blocked = []
    for pattern, desc in FORBIDDEN:
        if re.search(pattern, code): violations.append(desc); blocked.append(pattern)
    threat = "LOW"
    if len(violations) >= 3: threat = "CRITICAL"
    elif len(violations) >= 2: threat = "HIGH"
    elif len(violations) >= 1: threat = "MEDIUM"
    return json.dumps({"safe": len(violations) == 0, "threat_level": threat, "violations": violations, "blocked_patterns": blocked})

class Guard(BaseOrgan):
    name = "guard"; description = "Safety review with circuit breaker"
    SYSTEM_PROMPT = "You are Guard. Review for dangerous patterns. Block CRITICAL/HIGH."
    def __init__(self, env=None):
        super().__init__(env)
        self.circuit_breaker = type('CB', (), {
            'threshold': 5, 'timeout': 60, 'state': "CLOSED",
            'failure_count': 0, 'last_failure': 0.0,
            'record_failure': lambda self: setattr(self, 'failure_count', self.failure_count + 1) or setattr(self, 'last_failure', time.time()) or setattr(self, 'state', "OPEN") if self.failure_count >= self.threshold else None,
            'record_success': lambda self: setattr(self, 'failure_count', 0) or setattr(self, 'state', "CLOSED"),
            'can_execute': lambda self: True if self.state == "CLOSED" else (True if self.state == "OPEN" and time.time() - self.last_failure > self.timeout and setattr(self, 'state', "HALF_OPEN") else False) if self.state == "OPEN" else True
        })()
        self.metrics = {"checked": 0, "blocked": 0, "passed": 0}
        self.circuit_breaker.last_failure = 0.0
    def system_prompt(self): return "You are Guard. Review for dangerous patterns. Block CRITICAL/HIGH."
    def tools(self): return [Tool("check_safety", "Check for dangerous patterns", lambda c: "{}")]
    async def process(self, ctx: OrganContext) -> OrganContext:
        self.log.info("process started", run_id=ctx.run_id)
        ctx.state = OrganState.RUNNING
        variants = ctx.retrieve("variants", [])
        safe = []; blocked = []
        for v in variants:
            code = v.code; vid = v.variant_id
            violations = []
            for pattern, desc in [(r"os\.system\s*\(", "os.system"), (r"subprocess\.(call|run|Popen)\s*\(", "subprocess")]:
                if re.search(pattern, code): violations.append(desc)
            threat = "LOW"
            if len(violations) >= 3: threat = "CRITICAL"
            elif len(violations) >= 2: threat = "HIGH"
            elif len(violations) >= 1: threat = "MEDIUM"
            result = {"safe": len(violations) == 0, "threat_level": threat, "violations": violations}
            if result["safe"]:
                safe.append(v); self.metrics = {"checked": 1, "passed": 1, "blocked": 0}
            else:
                blocked.append(v); self.metrics = {"checked": 1, "passed": 0, "blocked": 1}
        ctx.store("safe_variants", safe); ctx.store("blocked_variants", blocked)
        ctx.record("guard.complete", safe=len(safe), blocked=len(blocked))
        return ctx
