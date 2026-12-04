from typing import Literal
from pydantic import BaseModel

class CustomerResult(BaseModel):
    customer_id: int
    name: str
    email: str
    total_spent: float

class AgentDecision(BaseModel):
    action: Literal["clarify", "query"]
    message: str
    sql_query: str

class AgentResponse(BaseModel):
    answer: str
