"""Streamlit UI for the NotebookLM-style source-collection agent (Stage C).

Run with:  streamlit run app.py
"""

from __future__ import annotations

import os
import uuid

import streamlit as st
from langgraph.types import Command

from agent import (
    MODEL,
    build_agent,
    build_decisions,
    last_ai_text,
    pending_sources,
    required_keys,
)

st.set_page_config(page_title="NotebookLM בקטנה", page_icon="🔎", layout="centered")


# --------------------------------------------------------------------------- #
# Environment / API keys (only what the chosen model needs)                    #
# --------------------------------------------------------------------------- #
missing = [k for k in required_keys() if not os.getenv(k)]
if missing:
    st.error(
        "חסרים מפתחות API: " + ", ".join(missing) + ".\n\n"
        "צרי קובץ `.env` (ראי `.env.example`) עם המפתחות, או הגדירי אותם "
        "כמשתני סביבה, ואז הריצי מחדש."
    )
    st.stop()


# --------------------------------------------------------------------------- #
# Session state                                                                #
# --------------------------------------------------------------------------- #
if "agent" not in st.session_state:
    st.session_state.agent = build_agent()
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []       # [{"role": ..., "content": ...}]
    st.session_state.pending = None      # list[source dict] awaiting approval

agent = st.session_state.agent
config = {"configurable": {"thread_id": st.session_state.thread_id}}


def handle_result(result: dict) -> None:
    """Route an agent result: either surface a source-approval step or a reply."""
    sources = pending_sources(result)
    if sources:
        st.session_state.pending = sources
    else:
        st.session_state.pending = None
        text = last_ai_text(result)
        if text:
            st.session_state.messages.append({"role": "assistant", "content": text})


# --------------------------------------------------------------------------- #
# Sidebar                                                                      #
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.header("⛓️‍💥 NotebookLM בקטנה")
    st.caption("Agent שאוסף מקורות מידע מהאינטרנט על נושא לבחירתך.")
    st.write(f"**מודל:** `{MODEL}`")
    st.divider()
    if st.button("🔄 שיחה חדשה"):
        for key in ("agent", "thread_id", "messages", "pending"):
            st.session_state.pop(key, None)
        st.rerun()


# --------------------------------------------------------------------------- #
# Chat history                                                                 #
# --------------------------------------------------------------------------- #
st.title("🔎 איסוף מקורות מידע")
st.caption("כתבי נושא, ה-Agent יחפש מקורות, ואת תבחרי אילו לשמור לפני הסיכום.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# --------------------------------------------------------------------------- #
# Human-in-the-loop: source selection                                          #
# --------------------------------------------------------------------------- #
if st.session_state.pending is not None:
    sources = st.session_state.pending
    with st.chat_message("assistant"):
        st.markdown(f"מצאתי **{len(sources)} מקורות**. בחרי אילו לשמור להמשך העבודה 👇")

        with st.form("source_selection"):
            flags = []
            for i, s in enumerate(sources):
                title = s.get("title") or s.get("url") or f"מקור {i + 1}"
                flags.append(st.checkbox(f"**{i + 1}. {title}**", value=True, key=f"src_{i}"))
                url = s.get("url", "")
                snippet = s.get("snippet", "")
                st.caption((f"{url}\n\n{snippet}").strip())
            col1, col2 = st.columns(2)
            approve = col1.form_submit_button("✅ אשר מקורות נבחרים", use_container_width=True)
            reject = col2.form_submit_button("❌ דחה הכל", use_container_width=True)

    if approve or reject:
        keep = [] if reject else [i for i, f in enumerate(flags) if f]
        decisions = build_decisions(sources, keep)
        st.session_state.pending = None
        with st.spinner("מסכם את המקורות שאושרו..."):
            result = agent.invoke(Command(resume={"decisions": decisions}), config)
        handle_result(result)
        st.rerun()


# --------------------------------------------------------------------------- #
# Chat input (disabled while awaiting a source decision)                       #
# --------------------------------------------------------------------------- #
if st.session_state.pending is None:
    prompt = st.chat_input("על איזה נושא לחפש מקורות?")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.spinner("מחפש מקורות באינטרנט..."):
            result = agent.invoke({"messages": [{"role": "user", "content": prompt}]}, config)
        handle_result(result)
        st.rerun()
