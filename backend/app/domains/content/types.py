import uuid
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class PostDTO:
    id: int
    author_id: uuid.UUID
    text: str
    media_path: str | None
    original_post_id: int | None
    created_at: datetime

@dataclass(frozen=True)
class CommentDTO:
    id: int
    post_id: int
    author_id: uuid.UUID
    text: str
    parent_comment_id: int | None
    created_at: datetime
