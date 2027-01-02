import operator
from typing import Annotated

from langchain.agents.middleware import AgentState

from app.features.agent.v1.schemas import (
    ModelTokenUsage,
)


def add_node_token_usage(
    current_usage: dict[str, ModelTokenUsage], new_usage: dict[str, ModelTokenUsage]
) -> dict[str, ModelTokenUsage]:
    updated_usage = dict(current_usage)
    for node_name, usage in new_usage.items():
        updated_usage[node_name] = (
            updated_usage[node_name] + usage if node_name in updated_usage else usage
        )
    return updated_usage


class AgentStateSchema(AgentState):
    user_question: str
    latencies_per_node: Annotated[list[dict[str, float]], operator.add]
    token_usage_per_node: Annotated[dict[str, ModelTokenUsage], add_node_token_usage]
