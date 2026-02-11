import uuid
from datetime import datetime
from pydantic import BaseModel

from app.domains.socialgraph.schemas import UserBrief

class ChatRead(BaseModel):
    id: int
    member_ids: list[uuid.UUID]
    other_user: UserBrief | None = None
    last_message_text: str | None = None
    last_message_at: datetime | None = None

class ChatList(BaseModel):
    items: list[ChatRead]

class MessageRead(BaseModel):
    id: int
    chat_id: int
    sender_id: uuid.UUID
    text: str
    created_at: datetime

class MessageList(BaseModel):
    items: list[MessageRead]
    limit: int
    offset: int

class CreateChatResponse(BaseModel):
    chat: ChatRead
