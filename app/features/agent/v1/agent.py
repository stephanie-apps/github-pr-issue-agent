from langchain.agents import create_agent
from langchain.agents.middleware import (
    HumanInTheLoopMiddleware,
    SummarizationMiddleware,
)

from app.core.config import settings
from app.features.agent.v1.llm import get_llm_client
from app.features.agent.v1.nodes import (
    output_guardrail,
    track_model_metrics,
    track_tool_metrics,
)
from app.features.agent.v1.prompts.prompt_loader import get_prompt_content
from app.features.agent.v1.state import AgentStateSchema


def create_workflow(
    agent_prompt_name: str,
    checkpointer,
    tools: list,
    interrupt_on: dict[str, bool] | None = None,
):
    prompt_content = get_prompt_content(prompt_name=agent_prompt_name)
    llm = get_llm_client(prompt_content.model_settings)

    middleware = [
        track_model_metrics,
        track_tool_metrics,
        SummarizationMiddleware(
            model=settings.message_summarization_model,
            trigger=(
                "tokens",
                settings.message_history_summarization_token_threshold,
            ),
            keep=("messages", settings.number_of_kept_messages),
        ),
    ]

    if interrupt_on:
        middleware.append(HumanInTheLoopMiddleware(interrupt_on=interrupt_on))

    middleware.append(output_guardrail)

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=prompt_content.system_prompt,
        state_schema=AgentStateSchema,
        checkpointer=checkpointer,
        middleware=middleware,
    )
