"""
OrganRegistry — central registry for organ management and pipeline building.

Provides:
  - register / unregister organs by name
  - get / list registered organs
  - build_pipeline() to chain organs in sequence
  - run_pipeline() to execute the full pipeline
"""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Dict, List, Optional, Type

from .base import BaseOrgan, OrganEnv, OrganLogger, OrganState


class OrganRegistry:
    """
    Central registry for Protogonos organs.

    Usage:
        registry = OrganRegistry()
        registry.register("taotie", TaotieOrgan)
        registry.register("nuwa", NuwaOrgan)
        pipeline = registry.build_pipeline(["taotie", "nuwa", "darwin"])
        results = await registry.run_pipeline(pipeline, initial_input)
    """

    def __init__(self, env: Optional[OrganEnv] = None) -> None:
        self._env = env or OrganEnv()
        self._logger = OrganLogger("registry", self._env.log_level)
        self._organ_classes: Dict[str, Type[BaseOrgan]] = {}
        self._organ_instances: Dict[str, BaseOrgan] = {}

    # ---- Registration -----------------------------------------------------

    def register(self, name: str, organ_class: Type[BaseOrgan]) -> None:
        """Register an organ class under a name."""
        if not issubclass(organ_class, BaseOrgan):
            raise TypeError(f"{organ_class.__name__} is not a BaseOrgan subclass")
        self._organ_classes[name] = organ_class
        self._logger.info("registered", name=name, cls=organ_class.__name__)

    def unregister(self, name: str) -> None:
        """Remove a registration."""
        self._organ_classes.pop(name, None)
        self._organ_instances.pop(name, None)
        self._logger.info("unregistered", name=name)

    def get(self, name: str) -> BaseOrgan:
        """
        Get (or lazily instantiate) an organ by name.
        Returns a built instance.
        """
        if name in self._organ_instances:
            return self._organ_instances[name]
        if name not in self._organ_classes:
            raise KeyError(f"No organ registered under '{name}'")
        cls = self._organ_classes[name]
        instance = cls(env=self._env)
        instance.build()
        self._organ_instances[name] = instance
        return instance

    def get_class(self, name: str) -> Type[BaseOrgan]:
        """Get the registered class (not an instance) by name."""
        if name not in self._organ_classes:
            raise KeyError(f"No organ registered under '{name}'")
        return self._organ_classes[name]

    def list_registered(self) -> List[str]:
        """List all registered organ names."""
        return list(self._organ_classes.keys())

    def list_instances(self) -> List[str]:
        """List names of already-instantiated organs."""
        return list(self._organ_instances.keys())

    def info(self) -> Dict[str, Any]:
        """Return registry status."""
        return {
            "registered": {
                name: cls.__name__ for name, cls in self._organ_classes.items()
            },
            "instances": {
                name: inst.admin() for name, inst in self._organ_instances.items()
            },
        }

    # ---- Pipeline ---------------------------------------------------------

    def build_pipeline(
        self, organ_names: List[str]
    ) -> List[BaseOrgan]:
        """
        Build a pipeline of organ instances in the given order.
        Each organ is lazily instantiated and built.
        """
        pipeline: List[BaseOrgan] = []
        for name in organ_names:
            organ = self.get(name)
            pipeline.append(organ)
        self._logger.info("pipeline_built", organs=organ_names)
        return pipeline

    async def run_pipeline(
        self,
        pipeline: List[BaseOrgan],
        initial_input: Any,
        *,
        stop_on_error: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute a pipeline: each organ's process() feeds into the next.

        Returns:
            {
                "run_id": str,
                "stages": [ {"organ": name, "output": ..., "duration": float, "error": ...} ],
                "final_output": Any,
                "success": bool,
            }
        """
        run_id = uuid.uuid4().hex[:12]
        self._logger.info("pipeline_start", run_id=run_id, stages=len(pipeline))

        stages: List[Dict[str, Any]] = []
        current_input = initial_input
        success = True

        for organ in pipeline:
            organ_name = organ.__class__.__name__
            stage_result: Dict[str, Any] = {
                "organ": organ_name,
                "run_id": run_id,
            }

            t0 = time.time()
            try:
                await organ.start()
                output = await organ.process(current_input)
                await organ.shutdown()

                stage_result["output"] = output
                stage_result["duration"] = time.time() - t0
                stage_result["metrics"] = dict(organ._ctx.metrics)
                current_input = output

            except Exception as exc:
                stage_result["error"] = str(exc)
                stage_result["duration"] = time.time() - t0
                self._logger.error(
                    "pipeline_stage_error",
                    organ=organ_name,
                    error=str(exc),
                )
                success = False
                if stop_on_error:
                    stages.append(stage_result)
                    break

            stages.append(stage_result)

        self._logger.info(
            "pipeline_done",
            run_id=run_id,
            success=success,
            stages=len(stages),
        )
        return {
            "run_id": run_id,
            "stages": stages,
            "final_output": current_input,
            "success": success,
        }

    async def shutdown_all(self) -> None:
        """Gracefully shut down all instantiated organs."""
        for name, organ in self._organ_instances.items():
            try:
                await organ.shutdown()
            except Exception as exc:
                self._logger.error("shutdown_error", organ=name, error=str(exc))
        self._organ_instances.clear()
        self._logger.info("all_shutdown")


# ---------------------------------------------------------------------------
# Convenience: pre-built default registry with all standard organs
# ---------------------------------------------------------------------------

def create_default_registry(env: Optional[OrganEnv] = None) -> OrganRegistry:
    """
    Create a registry pre-loaded with all standard Protogonos organs.
    """
    from .taotie import TaotieOrgan
    from .nuwa import NuwaOrgan
    from .darwin import DarwinOrgan
    from .pool import PoolOrgan
    from .guard import GuardOrgan

    registry = OrganRegistry(env)
    registry.register("taotie", TaotieOrgan)
    registry.register("nuwa", NuwaOrgan)
    registry.register("darwin", DarwinOrgan)
    registry.register("pool", PoolOrgan)
    registry.register("guard", GuardOrgan)
    return registry
