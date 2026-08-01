"""Strict API contracts for deterministic benchmark scores."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.benchmark.domain.enums import BenchmarkRunStatus, MetricDirection, MetricKey


class StrictBenchmarkContract(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class BenchmarkIdentity(StrictBenchmarkContract):
    id: UUID
    name: str
    version: str
    description: str
    formula_version: str


class MetricRead(StrictBenchmarkContract):
    id: UUID
    metric_key: MetricKey
    name: str
    description: str
    value_type: str
    unit: str
    direction: MetricDirection
    calculation_version: str
    run_value: int = Field(ge=0, le=1)
    awarded_points: int = Field(ge=0)
    maximum_points: int = Field(gt=0)
    position: int = Field(ge=0)
    evidence_references: dict[str, Any]


class ScoreRead(StrictBenchmarkContract):
    id: UUID
    score_name: str
    total_value: int = Field(ge=0, le=100)
    minimum_value: int = Field(ge=0, le=100)
    maximum_value: int = Field(ge=0, le=100)
    formula_version: str
    component_breakdown: list[dict[str, Any]]
    evidence_references: dict[str, Any]
    computed_at: datetime


class BenchmarkRunSummary(StrictBenchmarkContract):
    id: UUID
    project_id: UUID
    session_id: UUID
    status: BenchmarkRunStatus
    benchmark: BenchmarkIdentity
    simulator_seed: int
    environment_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    configuration_snapshot: dict[str, Any]
    failure_details: str | None
    started_at: datetime
    completed_at: datetime | None
    created_at: datetime
    total_value: int = Field(ge=0, le=100)
    maximum_value: int = Field(ge=0, le=100)


class BenchmarkRunRead(BenchmarkRunSummary):
    configuration_snapshot: dict[str, Any]
    failure_details: str | None
    metrics: list[MetricRead]
    score: ScoreRead
