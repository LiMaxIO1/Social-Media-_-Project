import uuid
from datetime import datetime
from pydantic import BaseModel

class OriginalPostRead(BaseModel):
    id: int
    author_id: uuid.UUID
    text: str
    media_url: str | None = None
    created_at: datetime

class PostRead(BaseModel):
    id: int
    author_id: uuid.UUID
    text: str
    media_url: str | None = None

    # Repost
    original_post_id: int | None = None
    original_post: OriginalPostRead | None = None

    # Social stats
    like_count: int = 0
    comment_count: int = 0
    liked_by_me: bool = False

    created_at: datetime

class PostList(BaseModel):
    items: list[PostRead]
    limit: int
    offset: int

class PostCreateResponse(BaseModel):
    post: PostRead

class CommentRead(BaseModel):
    id: int
    post_id: int
    author_id: uuid.UUID
    text: str
    parent_comment_id: int | None = None
    created_at: datetime

class CommentList(BaseModel):
    items: list[CommentRead]
    limit: int
    offset: int
