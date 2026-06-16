"""Circuit Breaker - failure threshold with half-open probe."""
from __future__ import annotations
import time
from enum import Enum

class CircuitState(Enum):
    CLOSED = "closed"; OPEN = "open"; HALF_OPEN = "half_open"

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
