import uuid
from typing import Sequence

from app.domains.content.types import PostDTO
from app.domains.content.repositories import PostRepository

async def create_post(
    repo: PostRepository,
    *,
    author_id: uuid.UUID,
    text: str,
    media_path: str | None,
    original_post_id: int | None = None,
) -> PostDTO:
    return await repo.create(author_id=author_id, text=text, media_path=media_path, original_post_id=original_post_id)

async def delete_post(
    repo: PostRepository,
    *,
    post_id: int,
    requester_id: uuid.UUID,
    is_admin: bool,
) -> None:
    await repo.delete(post_id=post_id, requester_id=requester_id, is_admin=is_admin)

async def list_all_posts(repo: PostRepository, *, limit: int, offset: int) -> Sequence[PostDTO]:
    return await repo.list_all(limit=limit, offset=offset)

async def list_my_posts(repo: PostRepository, *, author_id: uuid.UUID, limit: int, offset: int) -> Sequence[PostDTO]:
    return await repo.list_by_author(author_id=author_id, limit=limit, offset=offset)
