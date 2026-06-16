"""Goal-Driven Orchestrator."""
from __future__ import annotations
import time, logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from .goal_manager import GoalManager, Goal, GoalPriority, GoalStatus

logger = logging.getLogger("protogonos.orchestrator")

@dataclass
class EvolutionResult:
    goal_id: str; layer_id: int; direction: str; success: bool
    best_variant: Any = None; fitness_improvement: float = 0.0
    generations: int = 0; duration_seconds: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

class GoalDrivenOrchestrator:
    def __init__(self, config=None):
        self.config = config
        self.goal_manager = GoalManager(max_active_goals=10)
        self.evolution_history: List[EvolutionResult] = []
        self.current_iteration = 0
        self._organs: Dict[str, Any] = {}
        self._minerva_integration = None
        self._layer_states: Dict[int, Dict[str, Any]] = {}
        self._cycle_durations: List[float] = []

    def register_organs(self, organs: Dict[str, Any]):
        self._organs = organs
        logger.info(f"Registered organs: {list(organs.keys())}")

    def register_minerva_integration(self, integration: Any):
        self._minerva_integration = integration

    def create_goal(self, name: str, target_metrics: Dict[str, float],
                    target_layers: Optional[List[int]] = None,
                    target_directions: Optional[List[str]] = None,
                    priority: GoalPriority = GoalPriority.HIGH, **kwargs) -> Goal:
        goal = self.goal_manager.create_goal(name=name, description=f"Evolution goal: {name}",
                                             priority=priority, target_metrics=target_metrics,
                                             target_layers=target_layers or [],
                                             target_directions=target_directions or [], **kwargs)
        self.goal_manager.activate_goal(goal.id)
        logger.info(f"Created goal: {goal.name} ({goal.id})")
        return goal

    def select_next_action(self) -> Optional[Dict[str, Any]]:
        active = self.goal_manager.get_active_goals()
        if not active: return None
        goal = max(active, key=lambda g: g.priority.value)
        layer_id = goal.target_layers[0] if goal.target_layers else 0
        direction = goal.target_directions[0] if goal.target_directions else "performance"
        return {"goal_id": goal.id, "layer_id": layer_id, "direction": direction}

    def execute_evolution_step(self, goal_id: str, layer_id: int, direction: str) -> EvolutionResult:
        start = time.time(); success = True; improvement = 0.0; best = None
        try:
            if "nuwa" in self._organs and "darwin" in self._organs:
                # Run organ pipeline synchronously
                ctx = self._make_ctx({"genome_dict": {"fragments": [
                    {"fragment_id": "f1", "features": {"risk": 0.5, "quality": 0.3, "complexity": 0.7}}]}})
                ctx_nuwa = self._sync_process("nuwa", ctx)
                candidates = ctx_nuwa.retrieve("candidates", [])
                if candidates:
                    ctx_darwin = self._make_ctx({"candidates": candidates})
                    ctx_darwin = self._sync_process("darwin", ctx_darwin)
                    variants = ctx_darwin.retrieve("variants", [])
                    if variants and "pool" in self._organs:
                        ctx_pool = self._make_ctx({"variants": variants})
                        ctx_pool = self._sync_process("pool", ctx_pool)
                    if variants and "guard" in self._organs:
                        ctx_guard = self._make_ctx({"variants": variants})
                        ctx_guard = self._sync_process("guard", ctx_guard)
                        safe = ctx_guard.retrieve("safe_variants", [])
                        if safe:
                            best = max(safe, key=lambda v: getattr(v, "estimated_fitness", 0.5))
                            improvement = getattr(best, "estimated_fitness", 0.1)

            if layer_id not in self._layer_states:
                self._layer_states[layer_id] = {"iteration": 0, "mutations": []}
            self._layer_states[layer_id]["iteration"] += 1
            self.goal_manager.update_progress(goal_id, {f"layer_{layer_id}_score": improvement})
        except Exception as e:
            logger.error(f"Step failed: {e}"); success = False

        duration = time.time() - start
        self._cycle_durations.append(duration)
        self.current_iteration += 1
        result = EvolutionResult(goal_id=goal_id, layer_id=layer_id, direction=direction,
                                success=success, best_variant=best, fitness_improvement=improvement,
                                generations=self.current_iteration, duration_seconds=duration)
        self.evolution_history.append(result)
        logger.info(f"Step {self.current_iteration}: L{layer_id} {direction} "
                   f"{'OK' if success else 'FAIL'} Δ={improvement:.3f}")
        return result

    def run_evolution_cycle(self, max_steps: int = 100) -> List[EvolutionResult]:
        steps = []
        for _ in range(max_steps):
            action = self.select_next_action()
            if not action: break
            step = self.execute_evolution_step(**action)
            steps.append(step)
            goal = self.goal_manager.get_goal_by_id(action["goal_id"])
            if goal and goal.progress >= 1.0:
                self.goal_manager.complete_goal(action["goal_id"], success=True)
        return steps

    def get_status(self) -> Dict[str, Any]:
        active = self.goal_manager.get_active_goals()
        return {"current_iteration": self.current_iteration, "active_goals": len(active),
                "total_steps": len(self.evolution_history),
                "avg_duration": sum(self._cycle_durations[-10:]) / max(len(self._cycle_durations[-10:]), 1)}

    def _make_ctx(self, data: Dict[str, Any]):
        import asyncio
        from ..organs.base import OrganContext
        ctx = OrganContext()
        for k, v in data.items(): ctx.store(k, v)
        return ctx

    def _sync_process(self, organ_name: str, ctx):
        import asyncio
        organ = self._organs.get(organ_name)
        if not organ: return ctx
        try: return asyncio.run(organ.process(ctx))
        except: return ctx
