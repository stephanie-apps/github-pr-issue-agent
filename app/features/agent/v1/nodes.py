import time

from langchain.agents.middleware import (
    AgentState,
    ExtendedModelResponse,
    after_agent,
    wrap_model_call,
    wrap_tool_call,
)
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command

from app.features.agent.v1.guardrails import (
    check_output_safety,
)
from app.features.agent.v1.schemas import ModelTokenUsage
from app.features.agent.v1.utils import (
    log_node_latency_and_token_use,
    log_node_status,
)


@after_agent(can_jump_to=["model", "end"])
@log_node_latency_and_token_use
async def output_guardrail(state: AgentState, runtime: Runtime):
    log_node_status("Verifying AI safety")

    agent_response = state["messages"][-1]
    if (
        not isinstance(agent_response, AIMessage)
        or agent_response.tool_calls
        or not agent_response.content
    ):
        return None

    sanitized_response = await check_output_safety(agent_response)

    if sanitized_response != agent_response.content:
        return {
            "messages": [AIMessage(content=sanitized_response, id=agent_response.id)]
        }

    return None


@wrap_tool_call
async def track_tool_metrics(request, handler):
    start = time.perf_counter()
    tool_name = request.tool_call["name"]

    result = await handler(request)

    duration = round(time.perf_counter() - start, 3)
    latency = [{f"tool:{tool_name}": duration}]

    if isinstance(result, Command):
        update = dict(result.update or {})
        update["latencies_per_node"] = latency
        return Command(update=update, goto=result.goto, graph=result.graph)

    if isinstance(result, ToolMessage):
        return Command(
            update={
                "latencies_per_node": latency,
                "messages": [result],
            }
        )

    return result


@wrap_model_call
async def track_model_metrics(request, handler):
    log_node_status("Thinking...")
    start = time.perf_counter()

    with get_usage_metadata_callback() as cb:
        response = await handler(request)

    duration = round(time.perf_counter() - start, 3)
    updates: dict = {"latencies_per_node": [{"agent_llm": duration}]}

    if cb.usage_metadata:
        node_usage = sum(
            (ModelTokenUsage.from_stats(stats) for stats in cb.usage_metadata.values()),
            start=ModelTokenUsage(),
        )
        updates["token_usage_per_node"] = {"agent_llm": node_usage}

    return ExtendedModelResponse(
        model_response=response,
        command=Command(update=updates),
    )
