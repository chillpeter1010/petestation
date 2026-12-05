"""Shared role/scope-aware research wire contract used by Regression adapters."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Role = Literal["batter", "pitcher"]
Grain = Literal["player_season", "player_window", "player_pitch_type"]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ResearchScope(ContractModel):
    role: Role
    grain: Grain
    season: int
    start_date: date | None
    end_date: date | None
    # Canonical filter names/values; presentation filters do not belong here.
    filters: dict[str, str]

    @model_validator(mode="after")
    def valid_window(self):
        if self.grain == "player_window":
            if not self.start_date or not self.end_date:
                raise ValueError("player_window requires both dates")
            if not self.start_date <= self.end_date or any(
                d.year != self.season for d in (self.start_date, self.end_date)
            ):
                raise ValueError("window must be ordered within the selected season")
        elif self.start_date is not None or self.end_date is not None:
            raise ValueError("date filters require player_window grain")
        return self


class ResearchSource(ContractModel):
    kind: Literal["raw", "local_derived", "official_summary", "research_model", "contract_fixture"]
    locator: str
    version: str = Field(min_length=1)
    input_fingerprint: str = Field(min_length=1)
    source_through: date | None
    fetched_at: datetime | None
    scope: ResearchScope


class ResearchMetric(ContractModel):
    key: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    aliases: list[str]
    label: str
    description: str
    category: str
    role: Role
    unit: str
    scale: Literal["native", "percent_100", "fraction_1"]
    kind: Literal["count", "rate", "delta", "angle", "model", "metadata"]
    numerator: str | None
    denominator: str | None
    formula: str
    formula_version: str
    grains: list[Grain] = Field(min_length=1)
    aggregation: str
    supported_filters: list[str]
    support_unit: str
    minimum_support: int = Field(ge=0)
    source_id: str
    favorable_direction: Literal["higher", "lower"] | None
    lineage: list[str]
    research_only: bool


class ResearchValue(ContractModel):
    value: float | None
    status: Literal["available", "limited", "stale", "missing", "not_collected", "incompatible_scope"]
    supported_n: int | None = Field(ge=0)
    reason: str | None

    @model_validator(mode="after")
    def explicit_missingness(self):
        numeric = self.status in ("available", "limited", "stale")
        if numeric != (self.value is not None):
            raise ValueError("numeric status requires a value; missing status requires null")
        if self.status != "available" and not self.reason:
            raise ValueError("non-available values require a reason")
        return self


class ResearchObservation(ContractModel):
    observation_id: str
    player_id: int = Field(gt=0)
    name: str
    teams: list[str]
    pitch_type: str | None
    values: dict[str, ResearchValue]


class ResearchDataset(ContractModel):
    contract_version: Literal["research_workbench_v1"]
    purpose: Literal["production", "contract_fixture"]
    dataset_version: str = Field(min_length=1)
    # Adapter hashes scope + source/input/formula versions; never a page timestamp.
    scope_id: str = Field(min_length=1)
    scope: ResearchScope
    sources: dict[str, ResearchSource]
    metrics: list[ResearchMetric]
    rows: list[ResearchObservation]
    warnings: list[str]

    @model_validator(mode="after")
    def compatible_observations(self):
        names: set[str] = set()
        definitions = {}
        for metric in self.metrics:
            for name in [metric.key, *metric.aliases]:
                if name in names:
                    raise ValueError("metric keys/aliases must be globally unique")
                names.add(name)
            if metric.role != self.scope.role or metric.source_id not in self.sources:
                raise ValueError("metric role/source does not match dataset")
            definitions[metric.key] = metric
        ids, identities = set(), set()
        for row in self.rows:
            if (self.scope.grain == "player_pitch_type") != (row.pitch_type is not None):
                raise ValueError("pitch_type must occur only in player_pitch_type rows")
            identity = (row.player_id, row.pitch_type)
            if row.observation_id in ids or identity in identities:
                raise ValueError("duplicate observation/player identity; merge traded players")
            ids.add(row.observation_id)
            identities.add(identity)
            if row.values.keys() != definitions.keys():
                raise ValueError("each row must carry every canonical key, including nulls")
            for key, cell in row.values.items():
                metric = definitions[key]
                source = self.sources[metric.source_id]
                compatible = (
                    source.scope == self.scope
                    and self.scope.grain in metric.grains
                    and self.scope.filters.keys() <= set(metric.supported_filters)
                )
                if not compatible and cell.status != "incompatible_scope":
                    raise ValueError("incompatible source/grain/filter must remain explicit null")
                if compatible and cell.status == "incompatible_scope":
                    raise ValueError("incompatible_scope requires a scope/grain/filter mismatch")
                if cell.value is None:
                    continue
                if metric.scale == "percent_100" and not 0 <= cell.value <= 100:
                    raise ValueError("percent_100 value outside 0..100")
                if metric.scale == "fraction_1" and not 0 <= cell.value <= 1:
                    raise ValueError("fraction_1 value outside 0..1")
                if cell.status == "available" and (
                    cell.supported_n is None or cell.supported_n < metric.minimum_support
                ):
                    raise ValueError("available requires known support meeting the minimum")
        if self.purpose == "production" and any(
            source.kind == "contract_fixture" for source in self.sources.values()
        ):
            raise ValueError("contract fixtures cannot be published as production")
        return self
