"""Terminal runner for the source-collection agent.

Run with:  python cli.py

A minimal loop that shows the same three stages as the UI:
search -> human approval of sources -> initial summary.
"""

from __future__ import annotations

import os
import uuid

from langgraph.types import Command

from agent import (
    build_agent,
    build_decisions,
    last_ai_text,
    pending_sources,
    required_keys,
)


def _require_keys() -> None:
    missing = [k for k in required_keys() if not os.getenv(k)]
    if missing:
        raise SystemExit(
            "Missing API keys: " + ", ".join(missing) +
            ". Add them to a .env file (see .env.example) and retry."
        )


def _choose_sources(sources: list[dict]) -> list[int]:
    """Prompt the user to pick which sources to keep; return kept indices."""
    print("\n" + "=" * 60)
    print(f"Found {len(sources)} sources. Review and choose which to keep:\n")
    for i, s in enumerate(sources, 1):
        print(f"  [{i}] {s.get('title', s.get('url', 'source'))}")
        print(f"      {s.get('url', '')}")
        if s.get("snippet"):
            print(f"      {s['snippet']}")
    print("=" * 60)
    raw = input(
        "Keep which? (comma-separated numbers, 'all', or 'none'): "
    ).strip().lower()

    if raw in ("", "all"):
        return list(range(len(sources)))
    if raw == "none":
        return []
    kept = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit() and 1 <= int(part) <= len(sources):
            kept.append(int(part) - 1)
    return kept


def main() -> None:
    _require_keys()
    agent = build_agent()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    print("NotebookLM בקטנה — source collection agent")
    print("Type a topic to research, or 'exit' to quit.\n")

    while True:
        try:
            topic = input("Topic> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if topic.lower() in ("exit", "quit"):
            break
        if not topic:
            continue

        print("\nSearching the web...")
        result = agent.invoke(
            {"messages": [{"role": "user", "content": topic}]}, config
        )

        # Resolve every human-in-the-loop pause before showing the answer.
        while (sources := pending_sources(result)):
            keep = _choose_sources(sources)
            decisions = build_decisions(sources, keep)
            print("\nSummarizing approved sources...\n")
            result = agent.invoke(
                Command(resume={"decisions": decisions}), config
            )

        print(last_ai_text(result) or "(no answer produced)")
        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    main()
