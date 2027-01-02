import asyncio
from contextlib import asynccontextmanager
from typing import Annotated

from chainlit.utils import mount_chainlit
from fastapi import Depends, FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import v1_router
from app.core.config import settings
from app.core.database.session import get_session
from app.core.exceptions import DatabaseConnectionError
from app.core.logging import setup_logging
from app.core.middleware import (
    register_cors_middleware,
    register_exception_handlers,
    register_logging_middleware,
    register_rate_limiter,
    register_trusted_hosts_middleware,
)
from app.core.schemas import ApiResponse
from app.features.agent.v1.agent import create_workflow
from app.features.agent.v1.mcp import (
    ISSUE_ORGANIZER_INTERRUPT_ON,
    PR_REVIEW_INTERRUPT_ON,
    get_filtered_mcp_tools,
    get_mcp_adapter,
)

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with (
        AsyncConnectionPool(
            conninfo=settings.checkpointer_database_url,
            max_size=20,
            kwargs={"autocommit": True, "row_factory": dict_row},
        ) as pool,
        get_mcp_adapter() as adapter,
    ):
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()

        mcp_tools = await get_filtered_mcp_tools(adapter)

        app.state.checkpointer = checkpointer
        app.state.pr_reviewer_workflow = create_workflow(
            checkpointer=checkpointer,
            tools=mcp_tools,
            interrupt_on=PR_REVIEW_INTERRUPT_ON,
            agent_prompt_name="pr_reviewer_agent",
        )
        app.state.issue_organizer_workflow = create_workflow(
            checkpointer=checkpointer,
            tools=mcp_tools,
            interrupt_on=ISSUE_ORGANIZER_INTERRUPT_ON,
            agent_prompt_name="issue_organizer_agent",
        )
        yield


app = FastAPI(title=settings.api_name, version=settings.api_version, lifespan=lifespan)

app.include_router(v1_router, prefix="/api/v1")
mount_chainlit(
    app=app,
    target="frontend/frontend.py",
    path="/chat",
)

register_cors_middleware(app)
register_trusted_hosts_middleware(app)
register_rate_limiter(app)
register_exception_handlers(app)
register_logging_middleware(app)


@app.get("/")
def index():
    return ApiResponse(
        data={
            "api_info": {
                "name": settings.api_name,
                "version": settings.api_version,
            }
        }
    )


@app.get("/health")
async def health_check(session: Annotated[AsyncSession, Depends(get_session)]):
    """
    Verifies that the API is running and the database connection works
    """
    try:
        await asyncio.wait_for(session.execute(text("SELECT 1")), timeout=5.0)
        return ApiResponse(data={"database": "connected"})
    except (TimeoutError, SQLAlchemyError):
        raise DatabaseConnectionError
