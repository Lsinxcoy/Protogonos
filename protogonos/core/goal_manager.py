"""Goal management system."""
from __future__ import annotations
import time, uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

class GoalStatus(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class GoalPriority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class Goal:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    status: GoalStatus = GoalStatus.PENDING
    priority: GoalPriority = GoalPriority.MEDIUM
    target_metrics: Dict[str, float] = field(default_factory=dict)
    current_metrics: Dict[str, float] = field(default_factory=dict)
    target_layers: List[int] = field(default_factory=list)
    target_directions: List[str] = field(default_factory=list)
    progress: float = 0.0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    max_iterations: int = 100
    timeout_seconds: int = 3600

class GoalManager:
    def __init__(self, max_active_goals: int = 10):
        self.max_active_goals = max_active_goals
        self.goals: Dict[str, Goal] = {}
        self.completed_goals: List[Goal] = []

    def create_goal(self, name: str, description: str = "", priority: GoalPriority = GoalPriority.MEDIUM,
                    target_metrics: Optional[Dict[str, float]] = None,
                    target_layers: Optional[List[int]] = None,
                    target_directions: Optional[List[str]] = None,
                    max_iterations: int = 100, timeout_seconds: int = 3600) -> Goal:
        goal = Goal(name=name, description=description, priority=priority,
                    target_metrics=target_metrics or {}, target_layers=target_layers or [],
                    target_directions=target_directions or [],
                    max_iterations=max_iterations, timeout_seconds=timeout_seconds)
        self.goals[goal.id] = goal
        return goal

    def activate_goal(self, goal_id: str) -> bool:
        if goal_id not in self.goals:
            return False
        goal = self.goals[goal_id]
        if goal.status != GoalStatus.PENDING:
            return False
        active_count = sum(1 for g in self.goals.values() if g.status == GoalStatus.ACTIVE)
        if active_count >= self.max_active_goals:
            return False
        goal.status = GoalStatus.ACTIVE
        goal.updated_at = time.time()
        return True

    def update_progress(self, goal_id: str, current_metrics: Dict[str, float]) -> bool:
        if goal_id not in self.goals:
            return False
        goal = self.goals[goal_id]
        if goal.status != GoalStatus.ACTIVE:
            return False
        goal.current_metrics.update(current_metrics)
        goal.updated_at = time.time()
        if goal.target_metrics:
            completed = sum(1 for m, t in goal.target_metrics.items()
                          if m in goal.current_metrics and goal.current_metrics[m] >= t)
            goal.progress = completed / len(goal.target_metrics)
        return True

    def complete_goal(self, goal_id: str, success: bool = True) -> bool:
        if goal_id not in self.goals:
            return False
        goal = self.goals[goal_id]
        if goal.status != GoalStatus.ACTIVE:
            return False
        goal.status = GoalStatus.COMPLETED if success else GoalStatus.FAILED
        goal.completed_at = time.time()
        goal.updated_at = time.time()
        self.completed_goals.append(goal)
        del self.goals[goal_id]
        return True

    def get_active_goals(self) -> List[Goal]:
        return [g for g in self.goals.values() if g.status == GoalStatus.ACTIVE]

    def get_pending_goals(self) -> List[Goal]:
        return sorted([g for g in self.goals.values() if g.status == GoalStatus.PENDING],
                      key=lambda g: g.priority.value, reverse=True)

    def get_goal_by_id(self, goal_id: str) -> Optional[Goal]:
        return self.goals.get(goal_id) or next((g for g in self.completed_goals if g.id == goal_id), None)

    def get_statistics(self) -> Dict[str, Any]:
        active = len(self.get_active_goals())
        pending = len(self.get_pending_goals())
        completed = len([g for g in self.completed_goals if g.status == GoalStatus.COMPLETED])
        failed = len([g for g in self.completed_goals if g.status == GoalStatus.FAILED])
        return {"active_goals": active, "pending_goals": pending,
                "completed_goals": completed, "failed_goals": failed,
                "total_created": len(self.completed_goals) + active + pending}
