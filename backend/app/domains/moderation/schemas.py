import uuid
from datetime import datetime
from pydantic import BaseModel

from app.domains.socialgraph.schemas import UserBrief

class ReportCreateResponse(BaseModel):
    status: str

class PostModerationRead(BaseModel):
    id: int
    text: str
    media_url: str | None = None
    created_at: datetime
    author: UserBrief | None = None

class PostReportRead(BaseModel):
    id: int
    status: str
    created_at: datetime

    reason: str
    reporter: UserBrief | None = None
    post: PostModerationRead | None = None

class PostReportsResponse(BaseModel):
    items: list[PostReportRead]
    limit: int
    offset: int
