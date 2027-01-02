import uuid

from fastapi import APIRouter, BackgroundTasks, Request, status
from langchain_core.messages import AIMessage, HumanMessage

from app.core.exceptions import ResourceNotFoundException
from app.core.schemas import ApiResponse
from app.features.agent.v1.workflow import invoke_agent, resume_agent
from app.features.triage.v1.schemas.req import (
    ResumeTriageRequest,
    TriageRequest,
)

triage_router = APIRouter()


def _format_bug_report(payload: TriageRequest) -> str:
    return (
        f"Title: {payload.title}\n"
        f"Environment: {payload.environment}\n"
        f"Reporter: {payload.reporter or 'unknown'}\n"
        f"Session ID: {payload.session_id}\n"
        f"Details:\n{payload.description}"
    )


@triage_router.post("", status_code=status.HTTP_202_ACCEPTED)
async def trigger_triage(
    request_obj: Request,
    request: TriageRequest,
    background_tasks: BackgroundTasks,
):
    formatted_report = _format_bug_report(request)

    background_tasks.add_task(
        invoke_agent,
        formatted_report,
        request.session_id,
        return_state=request.return_state,
        return_metadata=request.return_metadata,
        workflow=request_obj.app.state.workflow,
    )

    return ApiResponse(
        data={
            "session_id": str(request.session_id),
            "status": "triage_started",
        }
    )


@triage_router.post("/resume")
async def resume_triage(
    request_obj: Request,
    request: ResumeTriageRequest,
    background_tasks: BackgroundTasks,
):
    decisions_payload = [d.model_dump(exclude_none=True) for d in request.decisions]

    background_tasks.add_task(
        resume_agent,
        decisions=decisions_payload,
        session_id=request.session_id,
        return_state=request.return_state,
        return_metadata=request.return_metadata,
        workflow=request_obj.app.state.workflow,
    )

    return ApiResponse(
        data={
            "session_id": str(request.session_id),
            "status": "triage_resumed",
        }
    )


@triage_router.get("/{thread_id}")
async def get_triage_status(thread_id: uuid.UUID, request: Request):
    workflow = request.app.state.workflow

    snapshot = await workflow.aget_state(
        {"configurable": {"thread_id": str(thread_id)}}
    )
    if not snapshot or not snapshot.values:
        raise ResourceNotFoundException()

    messages = snapshot.values.get("messages", [])
    conversation = [
        {
            "id": msg.id,
            "role": "user" if isinstance(msg, HumanMessage) else "assistant",
            "content": msg.content,
        }
        for msg in messages
        if isinstance(msg, (HumanMessage, AIMessage)) and msg.content
    ]

    pending_interrupt = None
    if snapshot.tasks and snapshot.tasks[0].interrupts:
        pending_interrupt = snapshot.tasks[0].interrupts[0].value

    return ApiResponse(
        data={
            "thread_id": str(thread_id),
            "status": "awaiting_approval" if pending_interrupt else "completed",
            "messages": conversation,
            "pending_interrupt": pending_interrupt,
        }
    )
