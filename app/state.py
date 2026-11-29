from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

class NLState(TypedDict):
    question: str
    schema: str
    sql_query: str
    query_result: list[dict]
    response: str
    interpreted_question: str

    clarification_question: str
    clarification_answer: str

    messages: Annotated[list[BaseMessage], add_messages]
    
    is_ambiguous: bool
    clarification_question: str
    
    retry_count: int

    error: str