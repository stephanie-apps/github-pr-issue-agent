import re

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("openai_key", re.compile(r"sk-[a-zA-Z0-9_-]{20,}")),
    ("github_token", re.compile(r"gh[pousr]_[a-zA-Z0-9]{20,}")),
    ("slack_token", re.compile(r"xox[baprs]-[a-zA-Z0-9-]{10,}")),
    ("postgres_uri", re.compile(r"postgres(?:ql)?://[^\s\"'`]+")),
    ("bearer_token", re.compile(r"Bearer\s+[a-zA-Z0-9._\-]{20,}")),
]


def redact_secrets(text: str) -> str:
    """Remove credentials, tokens, and connection strings from text."""
    sanitized = text
    for label, pattern in SECRET_PATTERNS:
        sanitized = pattern.sub(f"[REDACTED_{label.upper()}]", sanitized)
    return sanitized


async def check_output_safety(agent_response: str) -> str:
    """Output guardrail that checks model output safety."""
    sanitized_response = redact_secrets(agent_response)
    return sanitized_response


FALLBACK_MESSAGES: dict[str, str] = {
    "output_blocked": "I couldn't generate a safe response for that request.",
}
