from langchain.mcp import MCPAdapter

from app.core.config import settings

ALLOWED_MCP_TOOLS: set[str] = {
    # Postgres (Read-Only)
    "postgres_query",
    # GitHub Read
    "github_get_pull_request",
    "github_get_pull_request_files",
    "github_list_pull_requests",
    "github_search_issues",
    "github_search_code",
    "github_get_file_contents",
    # GitHub Write (Gated by HITL Interrupts)
    "github_create_pull_request_review",
    "github_add_issue_comment",
    "github_update_issue",
    # Slack Write
    "slack_slack_post_message",
}


PR_REVIEW_INTERRUPT_ON: dict[str, bool] = {
    "github_create_pull_request_review": True,
}

ISSUE_ORGANIZER_INTERRUPT_ON: dict[str, bool] = {
    "github_add_issue_comment": True,
    "github_update_issue": True,
}


def get_mcp_adapter() -> MCPAdapter:
    mcp_config = {
        "mcpServers": {
            "postgres": {
                "command": "npx",
                "args": [
                    "-y",
                    "@modelcontextprotocol/server-postgres",
                    settings.postgres_readonly_url,
                ],
            },
            "github": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-github"],
                "env": {
                    "GITHUB_PERSONAL_ACCESS_TOKEN": settings.github_personal_access_token.get_secret_value(),
                },
            },
            "slack": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-slack"],
                "env": {
                    "SLACK_BOT_TOKEN": settings.slack_bot_token.get_secret_value(),
                    "SLACK_TEAM_ID": settings.slack_team_id,
                },
            },
        }
    }
    return MCPAdapter(mcp_config)


async def get_filtered_mcp_tools(adapter: MCPAdapter) -> list:
    all_tools = await adapter.list_tools()
    filtered = [t for t in all_tools if t.name in ALLOWED_MCP_TOOLS]

    loaded_names = {t.name for t in filtered}
    missing_tools = ALLOWED_MCP_TOOLS - loaded_names
    if missing_tools:
        raise RuntimeError(f"Missing expected MCP tools at startup: {missing_tools}")

    return filtered
