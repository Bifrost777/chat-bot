from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import json
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: str
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Chat(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "New Chat"
    messages: List[Message] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CreateChatRequest(BaseModel):
    title: Optional[str] = "New Chat"

class SendMessageRequest(BaseModel):
    content: str

@api_router.post("/chat/new", response_model=Chat)
async def create_chat(request: CreateChatRequest):
    chat = Chat(title=request.title)
    doc = chat.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.chats.insert_one(doc)
    return chat

@api_router.get("/chats", response_model=List[Chat])
async def get_chats():
    chats = await db.chats.find({}, {"_id": 0}).sort("updated_at", -1).to_list(100)
    for chat in chats:
        if isinstance(chat['created_at'], str):
            chat['created_at'] = datetime.fromisoformat(chat['created_at'])
        if isinstance(chat['updated_at'], str):
            chat['updated_at'] = datetime.fromisoformat(chat['updated_at'])
        for msg in chat.get('messages', []):
            if isinstance(msg['timestamp'], str):
                msg['timestamp'] = datetime.fromisoformat(msg['timestamp'])
    return chats

@api_router.get("/chat/{chat_id}", response_model=Chat)
async def get_chat(chat_id: str):
    chat = await db.chats.find_one({"id": chat_id}, {"_id": 0})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    if isinstance(chat['created_at'], str):
        chat['created_at'] = datetime.fromisoformat(chat['created_at'])
    if isinstance(chat['updated_at'], str):
        chat['updated_at'] = datetime.fromisoformat(chat['updated_at'])
    for msg in chat.get('messages', []):
        if isinstance(msg['timestamp'], str):
            msg['timestamp'] = datetime.fromisoformat(msg['timestamp'])
    return chat

@api_router.delete("/chat/{chat_id}")
async def delete_chat(chat_id: str):
    result = await db.chats.delete_one({"id": chat_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"message": "Chat deleted"}

@api_router.get("/chats/search/{query}")
async def search_chats(query: str):
    chats = await db.chats.find(
        {"$or": [
            {"title": {"$regex": query, "$options": "i"}},
            {"messages.content": {"$regex": query, "$options": "i"}}
        ]},
        {"_id": 0}
    ).to_list(50)
    
    for chat in chats:
        if isinstance(chat['created_at'], str):
            chat['created_at'] = datetime.fromisoformat(chat['created_at'])
        if isinstance(chat['updated_at'], str):
            chat['updated_at'] = datetime.fromisoformat(chat['updated_at'])
        for msg in chat.get('messages', []):
            if isinstance(msg['timestamp'], str):
                msg['timestamp'] = datetime.fromisoformat(msg['timestamp'])
    return chats

async def stream_ai_response(chat_id: str, user_message: str):
    try:
        chat_data = await db.chats.find_one({"id": chat_id}, {"_id": 0})
        if not chat_data:
            yield f"data: {json.dumps({'error': 'Chat not found'})}\n\n"
            return
        
        user_msg = Message(role="user", content=user_message)
        user_msg_dict = user_msg.model_dump()
        user_msg_dict['timestamp'] = user_msg_dict['timestamp'].isoformat()
        
        await db.chats.update_one(
            {"id": chat_id},
            {
                "$push": {"messages": user_msg_dict},
                "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
            }
        )
        
        yield f"data: {json.dumps({'type': 'user_message', 'message': user_msg_dict})}\n\n"
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        llm_chat = LlmChat(
            api_key=api_key,
            session_id=chat_id,
            system_message="You are a helpful AI assistant."
        ).with_model("openai", "gpt-5.2")
        
        messages_history = chat_data.get('messages', [])
        conversation_context = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in messages_history[-10:]
        ])
        
        full_prompt = f"{conversation_context}\nuser: {user_message}" if conversation_context else user_message
        
        user_msg_obj = UserMessage(text=full_prompt)
        response = await llm_chat.send_message(user_msg_obj)
        
        ai_msg = Message(role="assistant", content=response)
        ai_msg_dict = ai_msg.model_dump()
        ai_msg_dict['timestamp'] = ai_msg_dict['timestamp'].isoformat()
        
        await db.chats.update_one(
            {"id": chat_id},
            {
                "$push": {"messages": ai_msg_dict},
                "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
            }
        )
        
        for i, char in enumerate(response):
            yield f"data: {json.dumps({'type': 'token', 'content': char})}\n\n"
            if i % 5 == 0:
                await asyncio.sleep(0.01)
        
        yield f"data: {json.dumps({'type': 'done', 'message': ai_msg_dict})}\n\n"
        
        if len(chat_data.get('messages', [])) == 0:
            title = user_message[:50] + ("..." if len(user_message) > 50 else "")
            await db.chats.update_one(
                {"id": chat_id},
                {"$set": {"title": title}}
            )
            yield f"data: {json.dumps({'type': 'title_update', 'title': title})}\n\n"
        
    except Exception as e:
        logging.error(f"Error in stream: {e}")
        yield f"data: {json.dumps({'error': str(e)})}\n\n"

@api_router.post("/chat/{chat_id}/message")
async def send_message(chat_id: str, request: SendMessageRequest):
    return StreamingResponse(
        stream_ai_response(chat_id, request.content),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()