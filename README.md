# MCP DevOps Copilot

<!-- Overview -->
AI DevOps Copilot built with FastAPI & LangGraph. Connects GitHub, Slack, and Postgres via MCP for automated PR review, issue triage and Slack HITL approvals.

<!-- System Architecture -->

## Tech Stack
* **Language:** Python 3.12+
* **API:** FastAPI, Pydantic v2, Alembic, SQLAlchemy v2, Uvicorn
* **Data Layer:** PostgreSQL 
* **AI Orchestration:** LangChain, LangGraph,Groq, Postgres MCP, Slack MCP, GitHub MCP
* **Observability**: Structlog 
* **DevOps:** Docker, Docker-Compose, GitHub Actions

<!-- Key Features -->
## Core Workflows

### 1. Automatic PR Reviewer Agent
When a pull request is opened or updated:
- **Regression & Diff Analysis:** Inspects the PR diff via GitHub MCP to flag potential logic regressions and identify issues addressed by the PR.
- **Live Database Integrity & Performance Checks:** Queries read-only Postgres metadata (`information_schema`, indexes, table sizes, and recent error patterns) to flag missing indexes, risky schema migrations, and query regressions.
- **Slack Summary & HITL Review Gate:** Posts a structured review report in Slack, which can be approved and posted as an official GitHub PR review.

### 2. Automatic Issue Organizer & Intelligence Copilot 
When a new GitHub issue is created:
- **Duplicate Issue & Recent PR Check:** Searches existing open issues for duplicates and checks recently merged PRs for updates that already address the issue.
- **Code & Log Root-Cause Investigation:** Searches relevant repository files and inspects Postgres error logs to pinpoint the root cause and propose a fix.
- **Slack Report & Actionable HITL Gates:** Posts findings and proposed fixes to Slack, which can be explicitly approved by a human to be posted as a GitHub comment, closed as a duplicate, or assigned as a task.



<!-- Security -->
## Security & Guardrails
- **Database Isolation:** Postgres MCP connects exclusively via a `SELECT`-only database role.
- **Bot Loop Prevention:** Webhook handlers automatically ignore events triggered by Bot accounts to prevent recursive loops.
- **Human-in-the-Loop Gates:** All external GitHub write actions (`create_pull_request_review`, `add_issue_comment`, `update_issue`) pause until explicitly approved.
- **Secret Redaction:** Output guardrails sanitize sensitive tokens, credentials, and PII before posting to Slack or GitHub.


## Quick Start 

### Prerequisites
* Docker and Docker-Compose installed.
* Active API key for Groq.
* GitHub Personal Access Token (`repo` scope)
* Slack Bot Token (`chat:write`, `channels:read` scopes) & Signing Secret


### Running the Service 
1. Clone the repository and navigate to the folder:
   ```bash
   git clone https://github.com/stephanie-apps/mcp-devops-copilot 
   cd mcp-devops-copilot
   ```

2. Rename the `.env.example` file in the root directory to `.env` and populate with your values
   ```bash
   cp .env.example .env
   ```
   
3. Start the API, PostgreSQL database and run Alembic migrations. This also creates the PostgreSQL readonly user for Postgres MCP readonly operations:
   ```bash
   docker compose up --build
   ```
   
## Usage
### Interactive API Documentation
* **Swagger UI:** `http://localhost:8000/docs`
* **ReDoc:** `http://localhost:8000/redoc`

<!-- API Endpoints -->
### API & Webhook Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/webhooks/github` | Receives GitHub `pull_request` and `issues` webhook events with `202 Accepted` response. |
| `POST` | `/api/v1/triage` | Manual JSON trigger for PR/issue investigation. |
| `POST` | `/api/v1/triage/slack` | Slack `/triage` command handler. |
| `POST` | `/api/v1/triage/resume` | Resumes a paused HITL thread (`approve`, `reject`, or `edit`). |
| `GET` | `/api/v1/triage/{thread_id}` | Inspects thread state, conversation history, and pending HITL interrupts. |

#### Example: Resuming a Paused HITL Action
- Approve PR Review comment and post on GitHub 
```bash
curl -X POST http://localhost:8000/api/v1/triage/resume \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "<thread-uuid>",
    "workflow_type": "pr_reviewer",
    "decisions": [{"type": "approve"}]
  }'
```

- Reject & close a new issue
```bash
curl -X POST http://localhost:8000/api/v1/triage/resume \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "<thread-uuid>",
    "workflow_type": "issue_organizer",
    "decisions": [
      {
        "type": "reject",
        "message": "Duplicate of issue #41."
      }
    ]
  }'
```

- Edit PR comment 
```bash 
curl -X POST http://localhost:8000/api/v1/triage/resume \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "<thread-uuid>",
    "workflow_type": "pr_reviewer",
    "decisions": [
      {
        "type": "edit",
        "edited_action": {
          "name": "github_create_pull_request_review",
          "args": {
            "owner": "your-org",
            "repo": "your-repo",
            "pull_number": 42,
            "event": "REQUEST_CHANGES",
            "body": "Please add an index on orders.promo_code."
          }
        }
      }
    ]
  }'
```
---

## License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see the [LICENSE](LICENSE) file for details.