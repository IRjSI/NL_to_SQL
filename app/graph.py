from langgraph.graph import StateGraph, START, END
from .state import NLState
from .nodes import (
    retrieve_schema,
    generate_sql_query,
    validate_sql,
    execute_sql,
    generate_response
)

builder = StateGraph(NLState)

MAX_RETRIES = 2

def route_after_validation(state: NLState):
    if not state["error"]:
        return "execute"

    if state["retry_count"] < MAX_RETRIES:
        return "retry"

    return "failed"

builder.add_node("retrieve_schema", retrieve_schema)
builder.add_node("generate_sql_query", generate_sql_query)
builder.add_node("validate_sql", validate_sql)
builder.add_node("execute_sql", execute_sql)
builder.add_node("generate_response", generate_response)

builder.add_edge(START, "retrieve_schema")
builder.add_edge("retrieve_schema", "generate_sql_query")
builder.add_edge("generate_sql_query", "validate_sql")
builder.add_conditional_edges(
    "validate_sql",
    route_after_validation, 
    {
        "execute": "execute_sql",
        "retry": "generate_sql_query",
        "failed": "generate_response",
    }
)
builder.add_edge("execute_sql", "generate_response")
builder.add_edge("generate_response", END)

graph = builder.compile()