from typing import TypedDict

class NLState(TypedDict):
    question: str
    schema: str
    sql_query: str
    query_result: list[dict]
    response: str
    
    is_ambiguous: bool
    clarification_question: str
    
    retry_count: int

    error: str