from typing import Any

from pydantic import BaseModel, Field, computed_field


class AgentLatency(BaseModel):
    total_latency: float
    latencies_per_node: list[dict[str, float]]


class ModelTokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    total_tokens: int = 0

    def __add__(self, other: "ModelTokenUsage") -> "ModelTokenUsage":
        return ModelTokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cached_tokens=self.cached_tokens + other.cached_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
        )

    @classmethod
    def from_stats(cls, stats: dict) -> "ModelTokenUsage":
        return cls(
            input_tokens=stats.get("input_tokens", 0),
            output_tokens=stats.get("output_tokens", 0),
            cached_tokens=stats.get("input_token_details", {}).get("cache_read", 0),
            total_tokens=stats.get("total_tokens", 0),
        )


class AgentTokenUsage(BaseModel):
    usage_by_node: dict[str, ModelTokenUsage] = Field(default_factory=dict)
    usage_by_model: dict[str, ModelTokenUsage] = Field(default_factory=dict)

    @computed_field
    @property
    def total_input_tokens(self) -> int:
        return sum(u.input_tokens for u in self.usage_by_model.values())

    @computed_field
    @property
    def total_output_tokens(self) -> int:
        return sum(u.output_tokens for u in self.usage_by_model.values())

    @computed_field
    @property
    def total_cached_tokens(self) -> int:
        return sum(u.cached_tokens for u in self.usage_by_model.values())

    @computed_field
    @property
    def total_tokens(self) -> int:
        return sum(u.total_tokens for u in self.usage_by_model.values())


class AgentResponseMetadata(BaseModel):
    latency_seconds: AgentLatency
    token_usage: AgentTokenUsage


class AgentResponse(BaseModel):
    answer: str
    state: dict[str, Any] | None = None
    interrupt: dict | Any | None = None
    metadata: AgentResponseMetadata | None = None
