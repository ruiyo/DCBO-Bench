import pytest

from dcbo_bench.spec import BenchmarkInstance, ConsensusMode, DecisionDomain, Track


def valid_instance():
    return {
        "schema_version": "dcbo.instance.v0",
        "instance_id": "num-demo-001",
        "track": "NUM",
        "source": {"name": "project-generated", "version": "0.1.0"},
        "agent_count": 5,
        "consensus_mode": "global_variable",
        "decision_domain": "continuous",
        "decision": {"dimension": 10, "bounds": [-5.0, 5.0]},
        "variable_ownership": {"mode": "replicated_common_vector"},
        "local_objectives": {"access": "local_oracle_only"},
        "communication_graph": {"type": "ring", "access": "neighbor_only"},
        "evaluation_budget": {"unit": "function_evaluations", "scope": "per_agent", "maximum": 10000},
        "environment": {"mode": "static"},
        "scoring": {"global_objective": "evaluator_only"},
    }


def test_valid_instance():
    instance = BenchmarkInstance.from_dict(valid_instance())
    assert instance.track is Track.NUM
    assert instance.consensus_mode is ConsensusMode.GLOBAL_VARIABLE
    assert instance.decision_domain is DecisionDomain.CONTINUOUS
    assert instance.agent_count == 5


def test_rejects_single_agent():
    data = valid_instance()
    data["agent_count"] = 1
    with pytest.raises(ValueError, match="at least two agents"):
        BenchmarkInstance.from_dict(data)


def test_rejects_missing_environment_mode():
    data = valid_instance()
    data["environment"] = {}
    with pytest.raises(ValueError, match="environment.mode"):
        BenchmarkInstance.from_dict(data)


def test_partial_consensus_can_omit_global_dimension():
    data = valid_instance()
    data["consensus_mode"] = "partial_shared"
    data["decision"].pop("dimension")
    instance = BenchmarkInstance.from_dict(data)
    assert instance.consensus_mode is ConsensusMode.PARTIAL_SHARED
