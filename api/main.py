from uuid import uuid4
from fastapi import FastAPI, HTTPException # type: ignore

from langgraph.types import Command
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
        snapshot = graph.get_state(config)

        is_interrupted = (
            any(task.interrupts for task in snapshot.tasks)
            if snapshot.tasks else False
        )

        if is_interrupted:
            result = graph.invoke(
                Command(resume=request.message),
                config=config
            )
        else:
            result = graph.invoke(
                {
                    "question": request.message,
                    "schema": "",
                    "sql_query": "",
                    "query_result": [],
                    "response": "",
                    "error": "",
                    "retry_count": 0,
                    "is_ambiguous": False,
                    "clarification_question": "",
                    "clarification_answer": "",
                    "interpreted_question": "",
                    "messages": [HumanMessage(content=request.message)]
                },
                config=config
            )

        # requested clarification?
        interrupts = result.get("__interrupt__", [])

        if interrupts:
            return ChatResponse(
                conversation_id=conversation_id,
                clarification_required=True,
                clarification_question=interrupts[0].value["question"]
            )

        return ChatResponse(
            conversation_id=conversation_id,
            response=result.get("response"),
            clarification_required=False,
            sql_query=result.get("sql_query"),
            query_result=result.get("query_result")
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