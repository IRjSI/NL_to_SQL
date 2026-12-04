from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from .state import NLState
from .nodes import (
    retrieve_schema,
    agent,
    ask_clarification,
    validate_and_execute,
    generate_response
)

checkpointer = InMemorySaver()

builder = StateGraph(NLState)

MAX_RETRIES = 2

def route_after_agent(state: NLState):

    # Agent needs clarification
    if state.get("clarification_question"):
        return "clarify"

    # Agent generated SQL
    return "query"

def route_after_execution(state: NLState):

    # Query executed successfully
    if not state.get("error"):
        return "success"

    # Retry if attempts remain
    if state.get("retry_count", 0) < MAX_RETRIES:
        return "retry"

    # Retry limit reached
    return "failed"


builder.add_node("retrieve_schema", retrieve_schema)
builder.add_node("agent", agent)
builder.add_node("ask_clarification", ask_clarification)
builder.add_node("validate_and_execute", validate_and_execute)
builder.add_node("generate_response", generate_response)


builder.add_edge(START, "retrieve_schema")
builder.add_edge("retrieve_schema", "agent")

builder.add_conditional_edges(
    "agent",
    route_after_agent,
    {
        "clarify": "ask_clarification",
        "query": "validate_and_execute"
    }
)

builder.add_edge("ask_clarification", "agent")

builder.add_conditional_edges(
    "validate_and_execute",
    route_after_execution, 
    {
        "success": "generate_response",
        "retry": "agent",
        "failed": "generate_response"
    }
)

builder.add_edge("generate_response", END)


graph = builder.compile(checkpointer=checkpointer)