from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver

from .state import NLState
from .nodes import retrieve_schema, agent
from .tools import execute_sql

checkpointer = InMemorySaver()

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