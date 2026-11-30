from pydantic import BaseModel
from typing import Optional, Any

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    conversation_id: str
    response: Optional[str] = None
    clarification_required: bool = False
    clarification_question: Optional[str] = None
    sql_query: Optional[str] = None
    query_result: Optional[list[dict[str, Any]]] = None