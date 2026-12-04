from uuid import uuid4

from fastapi import FastAPI, HTTPException # type: ignore
from langchain_core.messages import HumanMessage

from .schemas import ChatRequest, ChatResponse
from app.graph import graph

app = FastAPI(
    title="QueryMind API",
    description="Conversational Natural Language to SQL Agent",
    version="1.0.0"
)

@app.get("/health")
def health_check():
    return {
        "status": "Healthy",
        "application": "QueryMind"
    }

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid4())
    
    config = {
        "configurable": {
            "thread_id": conversation_id
        }
    }

    try:
        result = graph.invoke(
            {
                "question": request.message,
                "messages": [
                    HumanMessage(content=request.message)
                ]
            },
            config=config
        )

        # Find the latest assistant response
        response = ""

        for message in reversed(result["messages"]):
            if message.type == "ai" and not message.tool_calls:
                response = message.content
                break

        return ChatResponse(
            conversation_id=conversation_id,
            response=response
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.get("/conversations/{conversation_id}", response_model=ChatResponse)
def get_conversation_by_id(conversation_id: str):
    # get from db
    
    return {
        "conversation_id": conversation_id,
        "response": "///",
        "clarification_required": True,
        "clarification_question": "///",
        "sql_query": "SELECT ...",
        "query_result": []
    }