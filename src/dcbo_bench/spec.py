"""Validated metadata model for a DCBO-Bench instance.

This module validates public instance metadata only. It does not load hidden
scoring data, instantiate objective functions, or enforce process isolation.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple


class Track(str, Enum):
    NUM = "NUM"
    APP = "APP"
    MAC = "MAC"


class ConsensusMode(str, Enum):
    GLOBAL_VARIABLE = "global_variable"
    PARTIAL_SHARED = "partial_shared"


class DecisionDomain(str, Enum):
    CONTINUOUS = "continuous"
    DISCRETE = "discrete"
    MIXED = "mixed"


@dataclass(frozen=True)
class BenchmarkInstance:
    instance_id: str
    track: Track
    source: Mapping[str, Any]
    agent_count: int
    consensus_mode: ConsensusMode
    decision_domain: DecisionDomain
    decision_dimension: Optional[int]
    communication_graph: Mapping[str, Any]
    evaluation_budget: Mapping[str, Any]
    environment: Mapping[str, Any]
    schema_version: str = "dcbo.instance.v0"
    variable_ownership: Optional[Mapping[str, Any]] = None
    local_objectives: Optional[Mapping[str, Any]] = None
    scoring: Optional[Mapping[str, Any]] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BenchmarkInstance":
        required = (
            "instance_id", "track", "source", "agent_count",
            "consensus_mode", "decision_domain", "communication_graph",
            "evaluation_budget", "environment",
        )
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError("Missing required fields: " + ", ".join(missing))

        decision = data.get("decision") or {}
        dimension = decision.get("dimension")
        if dimension is not None and (not isinstance(dimension, int) or dimension <= 0):
            raise ValueError("decision.dimension must be a positive integer")

        instance = cls(
            schema_version=str(data.get("schema_version", "dcbo.instance.v0")),
            instance_id=str(data["instance_id"]),
            track=Track(data["track"]),
            source=data["source"],
            agent_count=int(data["agent_count"]),
            consensus_mode=ConsensusMode(data["consensus_mode"]),
            decision_domain=DecisionDomain(data["decision_domain"]),
            decision_dimension=dimension,
            communication_graph=data["communication_graph"],
            evaluation_budget=data["evaluation_budget"],
            environment=data["environment"],
            variable_ownership=data.get("variable_ownership"),
            local_objectives=data.get("local_objectives"),
            scoring=data.get("scoring"),
        )
        instance.validate()
        return instance

    def validate(self) -> None:
        if not self.instance_id.strip():
            raise ValueError("instance_id must not be empty")
        if self.agent_count < 2:
            raise ValueError("A distributed instance must contain at least two agents")
        if not isinstance(self.source, Mapping) or not self.source:
            raise ValueError("source must be a non-empty mapping")
        if not isinstance(self.communication_graph, Mapping) or not self.communication_graph:
            raise ValueError("communication_graph must be a non-empty mapping")
        if not isinstance(self.evaluation_budget, Mapping) or not self.evaluation_budget:
            raise ValueError("evaluation_budget must be a non-empty mapping")
        if not isinstance(self.environment, Mapping) or "mode" not in self.environment:
            raise ValueError("environment.mode is required")
        if self.consensus_mode == ConsensusMode.GLOBAL_VARIABLE and self.decision_dimension is None:
            raise ValueError("global-variable consensus requires decision.dimension")
