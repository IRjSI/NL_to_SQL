from uuid import uuid4

from fastapi import FastAPI, HTTPException # type: ignore
from fastapi.middleware.cors import CORSMiddleware # type: ignore
from langchain_core.messages import HumanMessage

from .schemas import (
    ChatRequest,
    ChatResponse,
    ConversationSummary,
    ConversationDetail,
    MessageItem,
)
from app.conversations import (
    create_conversation,
    list_conversations,
    get_conversation,
    touch_conversation,
)
from app.graph import graph
from app.conversations import initialize_db

initialize_db()

app = FastAPI(
    title="QueryMind API",
    description="Conversational Natural Language to SQL Agent",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {
        "status": "Healthy",
        "application": "QueryMind"
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    is_new = request.conversation_id is None
    
    conversation_id = request.conversation_id or str(uuid4())
    
    config = {
        "configurable": {
            "thread_id": conversation_id
        }
    }

    try:
    
        if is_new:
            title = request.message.strip()[:60]
            create_conversation(conversation_id, title)

        elif not get_conversation(conversation_id):
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        result = graph.invoke(
            {
                "question": request.message,
                "messages": [
                    HumanMessage(content=request.message)
                ]
            },
            config=config
        )

        response = ""

        for message in reversed(result["messages"]):
            if message.type == "ai" and not message.tool_calls:
                response = message.content
                break

        touch_conversation(conversation_id)

        return ChatResponse(
            conversation_id=conversation_id,
            response=response
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.get(
    "/conversations",
    response_model=list[ConversationSummary]
)
def get_conversations():

    return list_conversations()


@app.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation_details(conversation_id: str):

    conversation = get_conversation(conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    config = {
        "configurable": {
            "thread_id": conversation_id
        }
    }

    try:
        snapshot = graph.get_state(config)
        messages = snapshot.values.get("messages", [])

        history = []

        for message in messages:
            if message.type not in ("human", "ai"):
                continue

            if message.type == "ai" and message.tool_calls:
                continue

            if not isinstance(message.content, str) or not message.content:
                continue

            history.append(
                MessageItem(
                    role="user" if message.type == "human" else "assistant",
                    content=message.content
                )
            )
    
        return ConversationDetail(
            id=conversation["id"],
            title=conversation["title"],
            messages=history
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )