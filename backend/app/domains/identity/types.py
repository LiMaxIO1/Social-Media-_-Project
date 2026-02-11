import uuid
from dataclasses import dataclass

@dataclass(frozen=True)
class ProfileDTO:
    user_id: uuid.UUID
    nickname: str
    avatar_url: str | None
