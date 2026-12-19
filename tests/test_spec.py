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


@pytest.mark.parametrize("key,value", [
    ("agent_count", 2.5), ("agent_count", "3"), ("schema_version", "unknown"),
    ("decision", {"dimension": True}), ("environment", {"mode": "unknown"}),
    ("decision", {"dimension": 2, "bounds": [-1, -1]}), ("extra", 1)
])
def test_invalid_metadata(key, value):
    data = valid_instance()
    data[key] = value
    with pytest.raises(ValueError):
        BenchmarkInstance.from_dict(data)


def test_schema_and_redaction():
    import json
    from pathlib import Path
    import jsonschema
    import yaml
    from dcbo_bench.spec import describe
    from dcbo_bench.problem import shifted_sphere
    from dcbo_bench.multi_agent import allocation

    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root/"schemas/instance.schema.json").read_text())
    example = yaml.safe_load((root/"configs/instance.example.yaml").read_text())
    for item in (example, describe(shifted_sphere(), 500, "sphere"),
                 describe(allocation(), 500, "slots")):
        jsonschema.validate(item, schema)
        BenchmarkInstance.from_dict(item)
        assert "weights" not in json.dumps(item)
