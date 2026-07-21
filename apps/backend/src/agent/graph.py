"""LangGraph graph definition — minimal chatbot scaffold.

Exposed as graph id `agent` via `langgraph.json` at `./src/agent/graph.py:graph`.

This is intentionally the simplest possible LangGraph agent: a single node
that calls the LLM with the conversation history. `START -> chatbot -> END`,
no tools, no conditional routing. Extend this graph with your own nodes,
tools, and edges as your use case grows.
"""

from __future__ import annotations

import os

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph

from agent.state import AgentState

ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

llm = ChatAnthropic(model=ANTHROPIC_MODEL, temperature=0)

SYSTEM_PROMPT = "You are a helpful assistant."


async def chatbot(state: AgentState) -> AgentState:
    """Call the LLM with the conversation history and append its response."""
    messages = [("system", SYSTEM_PROMPT), *state["messages"]]
    response = await llm.ainvoke(messages)
    return {"messages": [response]}


builder = StateGraph(AgentState)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)

graph = builder.compile()
