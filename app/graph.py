import sqlite3

from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver # type: ignore

from .state import NLState
from .nodes import retrieve_schema, agent
from .tools import execute_sql

checkpoint_conn = sqlite3.connect(
    "database/querymind_checkpoints.sqlite",
    check_same_thread=False
)

checkpointer = SqliteSaver(checkpoint_conn)
checkpointer.setup()

builder = StateGraph(NLState)


builder.add_node("retrieve_schema", retrieve_schema)
builder.add_node("agent", agent)

builder.add_node(
    "tools",
    ToolNode([execute_sql])
)


builder.add_edge(START, "retrieve_schema")
builder.add_edge("retrieve_schema", "agent")

builder.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "tools",
        END: END
    }
)

builder.add_edge("tools", "agent")


graph = builder.compile(checkpointer=checkpointer)