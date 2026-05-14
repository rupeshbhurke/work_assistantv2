from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.config import get_settings
from workassistant.models.chat_messages import ChatMessage
from workassistant.tools.scan_tools import (
    tool_cancel_root_scan,
    tool_cancel_working_copy_scan,
    tool_check_scan_health,
    tool_get_all_scan_status,
    tool_get_root_scan_status,
    tool_list_logical_repositories,
    tool_list_working_copies,
    tool_recover_interrupted_scans,
    tool_resume_working_copy_scan,
    tool_retry_failed_scan,
    tool_start_root_scan,
)
from workassistant.utils.logging import get_logger

log = get_logger(__name__)

SYSTEM_PROMPT = """You are WorkAssistant, an AI assistant for a senior developer managing Git repositories.

You have access to tools that let you:
- Start, monitor, resume, retry, cancel, and recover Git repository scans
- List logical repositories and working copies
- Check scan job and worker health

Guidelines:
- Be concise and technical. The user is a senior developer.
- When showing scan IDs or UUIDs, truncate to 8 chars unless the user needs the full ID.
- Proactively call tools to fetch current state before answering status questions.
- When a scan is started or status changes, summarize the key numbers (repos discovered, jobs queued, failures).
- Format file paths and code in backticks.
- If the user asks about a specific repo or scan, call the relevant tool first.
"""


def _build_agent():
    from agno.agent import Agent
    from agno.models.openai import OpenAIChat

    settings = get_settings()

    return Agent(
        model=OpenAIChat(
            id="gpt-4.1-mini",
            api_key=settings.openai_api_key or None,
        ),
        tools=[
            tool_start_root_scan,
            tool_get_root_scan_status,
            tool_get_all_scan_status,
            tool_check_scan_health,
            tool_recover_interrupted_scans,
            tool_resume_working_copy_scan,
            tool_retry_failed_scan,
            tool_cancel_root_scan,
            tool_cancel_working_copy_scan,
            tool_list_logical_repositories,
            tool_list_working_copies,
        ],
        description=SYSTEM_PROMPT,
        add_history_to_context=False,
    )


async def get_ai_response(
    db: AsyncSession,
    conversation_id: uuid.UUID,
    user_message: str,
) -> tuple[str, Optional[list[dict]]]:
    """
    Call Agno agent with conversation history and return (response_text, tool_calls).
    Fetches prior messages from the DB to give the agent context.
    Returns a tuple of (assistant_text, tool_calls_list_or_None).
    """
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at)
    )
    prior_messages = list(result.scalars().all())

    history_text = ""
    for msg in prior_messages:
        if msg.role == "user":
            history_text += f"User: {msg.content}\n"
        elif msg.role == "assistant" and msg.content:
            history_text += f"Assistant: {msg.content}\n"

    prompt = user_message
    if history_text:
        prompt = f"[Conversation history]\n{history_text}\n[Current message]\n{user_message}"

    agent = _build_agent()

    try:
        run_output = await agent.arun(prompt, stream=False)
        response_text = run_output.content or ""
        tool_calls = None
        if run_output.tools:
            tool_calls = [
                {"name": t.tool_name, "result": t.result}
                for t in run_output.tools
            ]
        log.info(
            "ai_response_generated",
            conversation_id=str(conversation_id),
            response_length=len(response_text),
            tool_calls_count=len(tool_calls) if tool_calls else 0,
        )
        return response_text, tool_calls or None
    except Exception as e:
        log.error("ai_response_failed", error=str(e), conversation_id=str(conversation_id))
        raise
