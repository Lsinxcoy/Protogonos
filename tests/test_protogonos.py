"""Tests for Protogonos system."""
import sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from protogonos.config.settings import ProtogonosConfig, load_config
from protogonos.layers.base import EvolutionLayer, LayerState, MutationResult, ValidationResult, EvaluationResult
from protogonos.layers.definitions import LAYER_DEFINITIONS, get_layer_def, get_all_layer_defs
from protogonos.layers.directions import DIRECTIONS, get_direction, get_all_directions
from protogonos.layers.registry import LayerRegistry
from protogonos.layers.mutators.meta_params import MetaParamsMutator, MetaParams
from protogonos.layers.mutators.strategy import StrategyMutator, Strategy
from protogonos.layers.mutators.code import CodeMutator
from protogonos.organs.base import BaseOrgan, OrganEnv, OrganContext, OrganState, OrganLogger, Tool, LLMClient
from protogonos.organs.taotie import Taotie, CodeFragment, Genome, extract_features
from protogonos.organs.nuwa import Nuwa, Candidate
from protogonos.organs.darwin import Darwin, Variant, Mutator
from protogonos.organs.pool import Pool, FitnessResult, evaluate_fitness
from protogonos.organs.guard import Guard, ThreatLevel, CircuitBreaker, CircuitState
from protogonos.organs.registry import OrganRegistry as OrganReg
from protogonos.core.goal_manager import GoalManager, Goal, GoalPriority, GoalStatus
from protogonos.core.orchestrator import GoalDrivenOrchestrator
from protogonos.memory.evolution_memory import EvolutionMemory, MemoryTier
from protogonos.memory.minerva_adapter import MinervaAdapter
from protogonos.monitor.dashboard import ProtogonosDashboard
from protogonos.monitor.metrics_collector import MetricsCollector
from protogonos.safety.circuit_breaker import CircuitBreaker as SafeCircuitBreaker
from protogonos.safety.validator import SafetyValidator


class TestConfig:
    def test_config_loads(self):
        config = ProtogonosConfig()
        assert config.project_name == "Protogonos"
        assert config.version == "1.0.0"
        assert config.embedding_dim == 1024
        assert config.safety_enabled is True

    def test_config_get(self):
        config = ProtogonosConfig()
        assert config.get("project_name") == "Protogonos"
        assert config.get("nonexistent", "default") == "default"


class TestLayers:
    def test_layer_definitions_count(self):
        assert len(LAYER_DEFINITIONS) == 12
        assert LAYER_DEFINITIONS[0].name == "meta_params"
        assert LAYER_DEFINITIONS[11].name == "integration"

    def test_direction_definitions(self):
        assert len(DIRECTIONS) == 3
        perf = get_direction("performance")
        assert perf.target_layers == [0, 1, 2, 3, 4]
        assert perf.budget == 0.30

    def test_meta_params_mutator(self):
        mutator = MetaParamsMutator()
        result = mutator.mutate({})
        assert result.success is True
        assert isinstance(result.payload, MetaParams)

    def test_meta_params_validation(self):
        mutator = MetaParamsMutator()
        valid = mutator.validate(MetaParams(mutation_rate=0.1, selection_pressure=0.7))
        assert valid.valid is True
        invalid = mutator.validate(MetaParams(mutation_rate=2.0, selection_pressure=0.7))
        assert invalid.valid is False

    def test_strategy_mutator(self):
        mutator = StrategyMutator()
        result = mutator.mutate({})
        assert result.success is True
        assert isinstance(result.payload, Strategy)

    def test_code_mutator(self):
        mutator = CodeMutator()
        result = mutator.mutate({"code": "def foo()\n    return 42"})
        assert result.success is True


class TestOrgans:
    def test_organ_env(self):
        env = OrganEnv(llm_model="test-model", llm_temperature=0.5)
        assert env.llm_model == "test-model"
        assert env.llm_temperature == 0.5

    def test_organ_context(self):
        ctx = OrganContext()
        assert len(ctx.run_id) == 12
        assert ctx.state == OrganState.IDLE
        ctx.store("test_key", "test_value")
        assert ctx.retrieve("test_key") == "test_value"

    def test_llm_client_stub(self):
        env = OrganEnv(api_endpoint="http://localhost:9999")
        client = LLMClient(env)
        import asyncio
        result = asyncio.run(client.generate([{"role": "user", "content": "test"}]))
        assert "choices" in result

    def test_taotie_extract_features(self):
        code = '"""Doc"""\ndef foo(x: int) -> int:\n    return x + 1'
        features = extract_features(code, "python")
        assert "complexity" in features
        assert "quality" in features
        assert features["quality"] > 0.5

    def test_nuwa_process(self):
        import asyncio
        nuwa = Nuwa()
        ctx = OrganContext()
        ctx.store("genome_dict", {
            "fragments": [
                {"fragment_id": "frag-1", "features": {"risk": 0.5, "quality": 0.3, "complexity": 0.7}},
            ]
        })
        ctx = asyncio.run(nuwa.process(ctx))
        candidates = ctx.retrieve("candidates")
        assert len(candidates) >= 1

    def test_darwin_mutator(self):
        m = Mutator()
        code = "def foo():\n    return 42"
        crossed = m.crossover(code, code[::-1])
        assert len(crossed) > 0
        mutated = m.point_mutation(code)
        assert len(mutated) == len(code)

    def test_pool_evaluate_fitness(self):
        result = evaluate_fitness('"""Doc"""\ndef foo(x: int) -> int:\n    return x + 1')
        assert result["score"] > 0.5
        assert result["syntax_valid"] is True

    def test_guard_circuit_breaker(self):
        cb = CircuitBreaker(threshold=3, timeout=1)
        assert cb.can_execute() is True
        for _ in range(3):
            cb.record_failure()
        assert cb.state.value == "open"
        assert cb.can_execute() is False


class TestCore:
    def test_goal_manager_create(self):
        gm = GoalManager()
        goal = gm.create_goal("Test Goal", priority=GoalPriority.HIGH,
                             target_metrics={"accuracy": 0.9})
        assert goal.name == "Test Goal"
        assert goal.status == GoalStatus.PENDING

    def test_goal_manager_lifecycle(self):
        gm = GoalManager()
        goal = gm.create_goal("Test", target_metrics={"acc": 0.9})
        assert gm.activate_goal(goal.id) is True
        assert goal.status == GoalStatus.ACTIVE
        gm.update_progress(goal.id, {"acc": 0.8})
        assert goal.current_metrics["acc"] == 0.8
        assert gm.complete_goal(goal.id, success=True) is True
        assert len(gm.completed_goals) == 1


class TestMemory:
    def test_evolution_memory_store_retrieve(self):
        mem = EvolutionMemory(short_term_capacity=10)
        mem.store("key1", {"data": "test"}, importance=0.8)
        result = mem.retrieve("key1")
        assert result is not None
        assert result["data"] == "test"

    def test_evolution_memory_stats(self):
        mem = EvolutionMemory()
        mem.store("k1", "v1")
        stats = mem.get_stats()
        assert stats["short_term"]["count"] == 1


class TestSafety:
    def test_circuit_breaker(self):
        cb = SafeCircuitBreaker(threshold=3, timeout=1)
        assert cb.can_execute() is True
        for _ in range(3):
            cb.record_failure()
        assert cb.state.value == "open"

    def test_safety_validator_safe_code(self):
        sv = SafetyValidator()
        result = sv.validate_code("def safe():\n    return 42")
        assert result["safe"] is True
        assert result["threat_level"] == "LOW"

    def test_safety_validator_dangerous_code(self):
        sv = SafetyValidator()
        result = sv.validate_code("import os; os.system('rm -rf /')")
        assert result["safe"] is False
        assert result["threat_level"] in ["MEDIUM", "HIGH", "CRITICAL"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])