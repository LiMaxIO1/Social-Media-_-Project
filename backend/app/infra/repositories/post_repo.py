from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import select, desc, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.content import Post
from app.domains.content.types import PostDTO

class SqlPostRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, author_id: uuid.UUID, text: str, media_path: str | None, original_post_id: int | None) -> PostDTO:
        post = Post(
            author_id=author_id,
            text=text or "",
            media_path=media_path,
            original_post_id=original_post_id,
        )
        self.session.add(post)
        await self.session.flush()  # assigns id
        await self.session.commit()  # IMPORTANT: persist changes (otherwise request rollback will lose the post)
        await self.session.refresh(post)
        return PostDTO(
            id=post.id,
            author_id=post.author_id,
            text=post.text,
            media_path=post.media_path,
            original_post_id=post.original_post_id,
            created_at=post.created_at,
        )

    async def delete(self, post_id: int, requester_id: uuid.UUID, is_admin: bool) -> None:
        # permission check: author or admin
        res = await self.session.execute(select(Post).where(Post.id == post_id))
        post = res.scalar_one_or_none()
        if post is None:
            return
        if (post.author_id != requester_id) and (not is_admin):
            raise PermissionError("Not allowed to delete this post")
        await self.session.execute(delete(Post).where(Post.id == post_id))
        await self.session.commit()

    async def list_all(self, limit: int, offset: int) -> Sequence[PostDTO]:
        q = select(Post).order_by(desc(Post.created_at)).limit(limit).offset(offset)
        res = await self.session.execute(q)
        posts = res.scalars().all()
        return [
            PostDTO(
                id=p.id,
                author_id=p.author_id,
                text=p.text,
                media_path=p.media_path,
                original_post_id=p.original_post_id,
                created_at=p.created_at,
            )
            for p in posts
        ]

    async def list_by_author(self, author_id: uuid.UUID, limit: int, offset: int) -> Sequence[PostDTO]:
        q = (
            select(Post)
            .where(Post.author_id == author_id)
            .order_by(desc(Post.created_at))
            .limit(limit)
            .offset(offset)
        )
        res = await self.session.execute(q)
        posts = res.scalars().all()
        return [
            PostDTO(
                id=p.id,
                author_id=p.author_id,
                text=p.text,
                media_path=p.media_path,
                original_post_id=p.original_post_id,
                created_at=p.created_at,
            )
            for p in posts
        ]
