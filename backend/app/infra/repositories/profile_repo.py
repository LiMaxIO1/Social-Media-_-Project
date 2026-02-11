from __future__ import annotations
# Stage 2 stub: repository implementations come in later stages.

import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.infra.db.models.identity import Profile
from app.domains.identity.types import ProfileDTO

class SqlProfileRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: uuid.UUID) -> ProfileDTO | None:
        res = await self.session.execute(select(Profile).where(Profile.user_id == user_id))
        p = res.scalar_one_or_none()
        if p is None:
            return None
        return ProfileDTO(user_id=p.user_id, nickname=p.nickname, avatar_url=p.avatar_url)

    async def update_nickname(self, user_id: uuid.UUID, nickname: str) -> ProfileDTO:
        raise NotImplementedError

    async def update_avatar(self, user_id: uuid.UUID, avatar_url: str | None) -> ProfileDTO:
        raise NotImplementedError
