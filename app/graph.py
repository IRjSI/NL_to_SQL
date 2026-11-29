from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from .state import NLState
from .nodes import (
    retrieve_schema,
    rewrite_question,
    analyze_question_node,
    ask_clarification,
    receive_clarification,
    generate_sql_query,
    validate_sql,
    execute_sql,
    generate_response
)

checkpointer = InMemorySaver()

builder = StateGraph(NLState)

MAX_RETRIES = 2

def route_after_validation(state: NLState):
    if not state["error"]:
        return "execute"

    if state["retry_count"] < MAX_RETRIES:
        return "retry"

    return "failed"

def route_after_analysis(state: NLState):
    if state["is_ambiguous"]:
        return "ambiguous"

    return "clear"

builder.add_node("retrieve_schema", retrieve_schema)
builder.add_node("rewrite_question", rewrite_question)
builder.add_node("analyze_question", analyze_question_node)
builder.add_node("ask_clarification", ask_clarification)
builder.add_node("receive_clarification", receive_clarification)
builder.add_node("generate_sql_query", generate_sql_query)
builder.add_node("validate_sql", validate_sql)
builder.add_node("execute_sql", execute_sql)
builder.add_node("generate_response", generate_response)

builder.add_edge(START, "retrieve_schema")
builder.add_edge("retrieve_schema", "rewrite_question")
builder.add_edge("rewrite_question", "analyze_question")
builder.add_conditional_edges(
    "analyze_question",
    route_after_analysis,
    {
        "clear": "generate_sql_query",
        "ambiguous": "ask_clarification"
    }
)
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
builder.add_edge("ask_clarification", "receive_clarification")
builder.add_edge("receive_clarification", "rewrite_question")
builder.add_edge("execute_sql", "generate_response")
builder.add_edge("generate_response", END)

graph = builder.compile(checkpointer=checkpointer)