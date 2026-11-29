from typing import Any
from pydantic import BaseModel

class CustomerResult(BaseModel):
    customer_id: int
    name: str
    email: str
    total_spent: float

class AgentResponse(BaseModel):
    answer: str
    data: list[dict[str, Any]]

class IsAmbiguous(BaseModel):
    is_ambiguous: bool
    clarification_question: str
    interpreted_question: str