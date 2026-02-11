import uuid
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class FriendRequestDTO:
    id: int
    from_user_id: uuid.UUID
    to_user_id: uuid.UUID
    status: str
    created_at: datetime
