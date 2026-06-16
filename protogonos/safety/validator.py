"""Safety Validator - input/output/state validation."""
from __future__ import annotations
import re
from typing import List, Dict, Any, Optional

FORBIDDEN_PATTERNS = [
    (r"os\.system\s*\(", "os.system"), (r"subprocess\.(call|run|Popen)\s*\(", "subprocess"),
    (r"eval\s*\(", "eval"), (r"exec\s*\(", "exec"), (r"__import__\s*\(", "dynamic import"),
    (r"import\s+ctypes", "ctypes"), (r"compile\s*\(", "compile"),
    (r"globals\s*\(\)", "globals"), (r"locals\s*\(\)", "locals"),
    (r"rm\s+-rf", "rm -rf"),
]

class SafetyValidator:
    def __init__(self, forbidden_patterns=None):
        self.forbidden_patterns = forbidden_patterns or FORBIDDEN_PATTERNS
    def validate_code(self, code: str) -> Dict[str, Any]:
        violations = []
        for pattern, desc in self.forbidden_patterns:
            if re.search(pattern, code): violations.append(desc)
        safe = len(violations) == 0
        threat = "LOW"
        if len(violations) >= 3: threat = "CRITICAL"
        elif len(violations) >= 2: threat = "HIGH"
        elif len(violations) >= 1: threat = "MEDIUM"
        return {"safe": safe, "threat_level": threat, "violations": violations}
    def validate_input(self, data: Any) -> Dict[str, Any]:
        errors = []
        if data is None: errors.append("Input is None")
        elif isinstance(data, str) and len(data) > 1000000: errors.append("Input too large")
        return {"valid": len(errors) == 0, "errors": errors}
