import time
import uuid
from typing import Any

import structlog
from langchain_core.callbacks import UsageMetadataCallbackHandler
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, Overwrite

from app.features.agent.v1.schemas import (
    AgentLatency,
    AgentResponse,
    AgentResponseMetadata,
    AgentTokenUsage,
    ModelTokenUsage,
)

logger = structlog.get_logger()


def reset_graph_state(user_question: str) -> dict:
    return {
        "user_question": user_question,
        "messages": [HumanMessage(content=user_question)],
        "generation_retry_count": 0,
        "latencies_per_node": Overwrite([]),
        "token_usage_per_node": Overwrite({}),
    }


def _build_response(
    response: dict[str, Any],
    latency: float,
    usage_cb: UsageMetadataCallbackHandler,
    return_state: bool,
    return_metadata: bool,
) -> AgentResponse:
    metadata = None
    if return_metadata:
        usage_by_model = {
            model_name: ModelTokenUsage.from_stats(stats)
            for model_name, stats in usage_cb.usage_metadata.items()
        }
        metadata = AgentResponseMetadata(
            latency_seconds=AgentLatency(
                total_latency=latency,
                latencies_per_node=response.get("latencies_per_node", []),
            ),
            token_usage=AgentTokenUsage(
                usage_by_node=response.get("token_usage_per_node", {}),
                usage_by_model=usage_by_model,
            ),
        )

    interrupts = response.get("__interrupt__")
    interrupt_payload = interrupts[0].value if interrupts else None

    return AgentResponse(
        answer="" if interrupt_payload else response["messages"][-1].content,
        interrupt=interrupt_payload,
        state=response if return_state else None,
        metadata=metadata,
    )


async def invoke_agent(
    user_question: str,
    session_id: uuid.UUID,
    workflow: CompiledStateGraph,
    callbacks: list[Any] | None = None,
    return_state: bool = False,
    return_metadata: bool = False,
) -> AgentResponse | None:
    try:
        usage_cb = UsageMetadataCallbackHandler()
        config: RunnableConfig = {
            "configurable": {"thread_id": str(session_id)},
            "callbacks": [*(callbacks or []), usage_cb],
        }

        inputs: Any = reset_graph_state(user_question)
        start_time = time.perf_counter()
        response = await workflow.ainvoke(input=inputs, config=config)
        latency = round(time.perf_counter() - start_time, 3)

        return _build_response(
            response, latency, usage_cb, return_state, return_metadata
        )
    except Exception:
        logger.exception("Agent invocation failed for session_id=%s", session_id)
        return None


async def resume_agent(
    decisions: list[dict[str, Any]],
    session_id: uuid.UUID,
    workflow: CompiledStateGraph,
    callbacks: list[Any] | None = None,
    return_state: bool = False,
    return_metadata: bool = False,
) -> AgentResponse | None:
    """Resume a paused HITL thread from its Postgres checkpoint."""
    try:
        usage_cb = UsageMetadataCallbackHandler()
        config: RunnableConfig = {
            "configurable": {"thread_id": str(session_id)},
            "callbacks": [*(callbacks or []), usage_cb],
        }

        start_time = time.perf_counter()
        response = await workflow.ainvoke(
            input=Command(resume={"decisions": decisions}),
            config=config,
        )
        latency = round(time.perf_counter() - start_time, 3)

        return _build_response(
            response, latency, usage_cb, return_state, return_metadata
        )
    except Exception:
        logger.exception("Agent resume failed for session_id=%s", session_id)
        return None
