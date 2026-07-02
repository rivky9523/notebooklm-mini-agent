"""Core agent for the NotebookLM-style source collection assistant.

Stage A  – a LangChain agent (``create_agent``) wired to Tavily web search.
Stage B  – Human-in-the-loop over the ``submit_sources`` tool + a checkpointer
           so the user approves which sources are kept before the summary.

Both the terminal runner (``cli.py``) and the Streamlit UI (``app.py``) import
from here so the agent behaviour lives in exactly one place.
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field

load_dotenv()

# The model can be swapped from the environment. We default to Claude Sonnet
# (a good quality/cost balance for a research-collection agent). Use e.g.
# MODEL="anthropic:claude-opus-4-8" for the most capable option.
MODEL = os.getenv("MODEL", "anthropic:claude-sonnet-4-6")

# The tool name the HITL middleware pauses on. Must match the tool's `.name`.
SUBMIT_TOOL_NAME = "submit_sources"


SYSTEM_PROMPT = """\
You are a research assistant that collects information sources on a topic the \
user provides. This is the *collection* stage of a NotebookLM-style workflow: \
your job is to find good source material, not (yet) to write a full report.

You MUST follow this process in order, and you MUST use the tools:
1. Given the user's topic, run several DIFFERENT `tavily_search` queries to \
find varied, high-quality, relevant sources. Vary the angle of your queries \
(overview, key facts, recent developments, different subtopics) to get good \
coverage. You decide how many searches are useful.
2. From the search results, assemble a list of candidate sources. For each one \
keep a short `title`, its `url`, and a one-to-two sentence `snippet` describing \
what it covers. Prefer authoritative and diverse sources; drop duplicates and \
low-quality results.
3. You MUST then call the `submit_sources` tool exactly once with that list. \
This is a mandatory approval gate. Do NOT write any overview or summary text \
until the `submit_sources` tool has returned. Writing a summary straight from \
the search results, or skipping `submit_sources`, is not allowed.
4. ONLY after the `submit_sources` tool returns (the user has approved the \
sources), write a concise initial overview of the topic (a few short \
paragraphs) grounded ONLY in the approved sources listed in that tool result, \
and reference the sources you used.

Always answer in the same language as the user's topic.
"""


class Source(BaseModel):
    """A single candidate source found on the web."""

    title: str = Field(description="Short title of the source")
    url: str = Field(description="URL of the source")
    snippet: str = Field(default="", description="1-2 sentence description of the source")


@tool
def submit_sources(sources: list[Source]) -> str:
    """Submit the collected candidate sources for the user to review and approve.

    Call this once, after searching, with all candidate sources. Each source has
    a `title`, a `url`, and a short `snippet`. The user reviews the list and
    approves (or trims) it before you continue to the summary.
    """
    if not sources:
        return "No sources were approved. Ask the user how they would like to proceed."
    lines = [f"{i}. {s.title}\n   {s.url}\n   {s.snippet}".rstrip()
             for i, s in enumerate(sources, 1)]
    return (
        "The user approved the following sources. Base your initial overview only "
        "on these:\n\n" + "\n".join(lines)
    )


def required_keys() -> list[str]:
    """Return the env vars that must be set for the currently selected model.

    Tavily is always needed for search. The LLM key depends on the provider in
    ``MODEL`` (e.g. a local ``ollama:...`` model needs no cloud key).
    """
    keys = ["TAVILY_API_KEY"]
    provider = MODEL.split(":", 1)[0]
    provider_key = {
        "anthropic": "ANTHROPIC_API_KEY",
        "openai": "OPENAI_API_KEY",
        "google_genai": "GOOGLE_API_KEY",
        "groq": "GROQ_API_KEY",
    }.get(provider)
    if provider_key:
        keys.append(provider_key)
    return keys


def build_agent(checkpointer: Any | None = None):
    """Build the compiled agent graph.

    Args:
        checkpointer: state store enabling memory + resume-after-interrupt.
            Defaults to an in-memory saver (fine for a single process / session).
    """
    if checkpointer is None:
        checkpointer = InMemorySaver()

    search = TavilySearch(
        max_results=int(os.getenv("TAVILY_MAX_RESULTS", "5")),
        topic="general",
        include_answer=False,
    )

    hitl = HumanInTheLoopMiddleware(
        interrupt_on={
            SUBMIT_TOOL_NAME: {
                "allowed_decisions": ["approve", "edit", "reject"],
                "description": "Review the sources the agent collected and choose "
                "which ones to keep.",
            }
        },
        description_prefix="Sources awaiting your approval",
    )

    return create_agent(
        model=MODEL,
        tools=[search, submit_sources],
        system_prompt=SYSTEM_PROMPT,
        middleware=[hitl],
        checkpointer=checkpointer,
    )


# --------------------------------------------------------------------------- #
# Helpers shared by the CLI and the Streamlit UI                              #
# --------------------------------------------------------------------------- #

def get_interrupt(result: dict) -> dict | None:
    """Return the pending HITL request payload, or None if not interrupted.

    The payload is a dict with ``action_requests`` and ``review_configs``.
    """
    interrupts = result.get("__interrupt__")
    if not interrupts:
        return None
    return interrupts[0].value


def pending_sources(result: dict) -> list[dict]:
    """Extract the list of candidate source dicts from a pending interrupt."""
    payload = get_interrupt(result)
    if not payload:
        return []
    for action in payload.get("action_requests", []):
        if action["name"] == SUBMIT_TOOL_NAME:
            return action["args"].get("sources", [])
    return []


def build_decisions(all_sources: list[dict], keep_indices: list[int]) -> list[dict]:
    """Translate a user's source selection into a HITL ``decisions`` payload.

    - keep everything  -> ``approve``
    - keep a subset    -> ``edit`` with the filtered source list
    - keep nothing     -> ``reject``
    """
    if not keep_indices:
        return [{
            "type": "reject",
            "message": "The user did not approve any of the collected sources.",
        }]
    if len(keep_indices) == len(all_sources):
        return [{"type": "approve"}]
    kept = [all_sources[i] for i in keep_indices]
    return [{
        "type": "edit",
        "edited_action": {"name": SUBMIT_TOOL_NAME, "args": {"sources": kept}},
    }]


def last_ai_text(result: dict) -> str:
    """Return the text of the final AI message in a result, normalised to a str."""
    for msg in reversed(result.get("messages", [])):
        if isinstance(msg, AIMessage):
            content = msg.content
            if isinstance(content, str):
                return content
            # Anthropic can return a list of content blocks.
            parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block["text"])
                elif isinstance(block, str):
                    parts.append(block)
            if parts:
                return "\n".join(parts)
    return ""
