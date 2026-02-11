from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import and_, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.content import Comment, Like

class SqlInteractionsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def like(self, post_id: int, user_id: uuid.UUID) -> None:
        res = await self.session.execute(
            select(Like).where(and_(Like.post_id == post_id, Like.user_id == user_id))
        )
        if res.scalar_one_or_none():
            return
        self.session.add(Like(post_id=post_id, user_id=user_id))
        await self.session.commit()

    async def unlike(self, post_id: int, user_id: uuid.UUID) -> None:
        await self.session.execute(
            delete(Like).where(and_(Like.post_id == post_id, Like.user_id == user_id))
        )
        await self.session.commit()

    async def list_comments(self, post_id: int, limit: int, offset: int) -> Sequence[Comment]:
        from sqlalchemy import desc
        res = await self.session.execute(
            select(Comment)
            .where(Comment.post_id == post_id)
            .order_by(desc(Comment.created_at))
            .limit(limit)
            .offset(offset)
        )
        return res.scalars().all()

    async def add_comment(
        self,
        post_id: int,
        author_id: uuid.UUID,
        text: str,
        parent_comment_id: int | None = None,
    ) -> Comment:
        c = Comment(post_id=post_id, author_id=author_id, text=text or "", parent_comment_id=parent_comment_id)
        self.session.add(c)
        await self.session.commit()
        await self.session.refresh(c)
        return c

    async def delete_comment(self, comment_id: int, requester_id: uuid.UUID, is_admin: bool) -> None:
        res = await self.session.execute(select(Comment).where(Comment.id == comment_id))
        c = res.scalar_one_or_none()
        if c is None:
            raise ValueError("Comment not found")
        if (c.author_id != requester_id) and (not is_admin):
            raise PermissionError("Not allowed")
        await self.session.execute(delete(Comment).where(Comment.id == comment_id))
        await self.session.commit()

    async def stats_for_posts(self, post_ids: list[int], me: uuid.UUID):
        if not post_ids:
            return {}, {}, set()

        # likes count
        res = await self.session.execute(
            select(Like.post_id, func.count(Like.id)).where(Like.post_id.in_(post_ids)).group_by(Like.post_id)
        )
        like_counts = {pid: cnt for pid, cnt in res.all()}

        # comments count
        res = await self.session.execute(
            select(Comment.post_id, func.count(Comment.id)).where(Comment.post_id.in_(post_ids)).group_by(Comment.post_id)
        )
        comment_counts = {pid: cnt for pid, cnt in res.all()}

        # liked by me
        res = await self.session.execute(
            select(Like.post_id).where(and_(Like.post_id.in_(post_ids), Like.user_id == me))
        )
        liked_set = {pid for (pid,) in res.all()}

        return like_counts, comment_counts, liked_set
