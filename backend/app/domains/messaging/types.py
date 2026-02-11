import uuid
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class ChatDTO:
    id: int
    created_at: datetime

@dataclass(frozen=True)
class MessageDTO:
    id: int
    chat_id: int
    sender_id: uuid.UUID
    text: str
    created_at: datetime
