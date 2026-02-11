import uuid
from datetime import datetime
from pydantic import BaseModel

class UserBrief(BaseModel):
    id: uuid.UUID
    email: str
    nickname: str
    avatar_url: str | None = None

class UserSearchResponse(BaseModel):
    items: list[UserBrief]

class FriendRequestRead(BaseModel):
    id: int
    from_user_id: uuid.UUID
    to_user_id: uuid.UUID
    status: str
    created_at: datetime
    from_user: UserBrief | None = None
    to_user: UserBrief | None = None

class FriendRequestsResponse(BaseModel):
    items: list[FriendRequestRead]

class FriendsListResponse(BaseModel):
    items: list[UserBrief]
