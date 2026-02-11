import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.domains.identity.dependencies import current_active_user
from app.domains.content.types import PostDTO
from app.domains.content import usecases
from app.domains.content.schemas import (
    CommentList,
    CommentRead,
    OriginalPostRead,
    PostCreateResponse,
    PostList,
    PostRead,
)
from app.infra.db.models.content import Post
from app.infra.db.models.identity import User
from app.infra.repositories.friends_repo import SqlFriendRepository
from app.infra.repositories.interactions_repo import SqlInteractionsRepository
from app.infra.repositories.post_repo import SqlPostRepository

router = APIRouter(prefix="/posts", tags=["posts"])

MEDIA_DIR = Path(os.getenv("MEDIA_DIR", "/app/media"))

def to_media_url(media_path: str | None) -> str | None:
    if not media_path:
        return None
    return f"/media/{media_path}"

def _map_original(p: Post | None) -> OriginalPostRead | None:
    if p is None:
        return None
    return OriginalPostRead(
        id=p.id,
        author_id=p.author_id,
        text=p.text,
        media_url=to_media_url(p.media_path),
        created_at=p.created_at,
    )

async def _enrich_posts(session: AsyncSession, posts: list[PostDTO], me_id: uuid.UUID) -> list[PostRead]:
    # Batch fetch originals (for reposts)
    original_ids = [p.original_post_id for p in posts if p.original_post_id is not None]
    originals_map: dict[int, Post] = {}
    if original_ids:
        res = await session.execute(select(Post).where(Post.id.in_(original_ids)))
        originals_map = {o.id: o for o in res.scalars().all()}

    interactions = SqlInteractionsRepository(session)
    like_counts, comment_counts, liked_set = await interactions.stats_for_posts([p.id for p in posts], me_id)

    out: list[PostRead] = []
    for p in posts:
        orig = originals_map.get(p.original_post_id) if p.original_post_id else None
        out.append(
            PostRead(
                id=p.id,
                author_id=p.author_id,
                text=p.text,
                media_url=to_media_url(p.media_path),
                original_post_id=p.original_post_id,
                original_post=_map_original(orig),
                like_count=int(like_counts.get(p.id, 0)),
                comment_count=int(comment_counts.get(p.id, 0)),
                liked_by_me=(p.id in liked_set),
                created_at=p.created_at,
            )
        )
    return out

@router.get("", response_model=PostList)
async def list_all_posts(
    limit: int = 20,
    offset: int = 0,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    limit = max(1, min(limit, 50))
    offset = max(0, offset)

    repo = SqlPostRepository(session)
    items = await usecases.list_all_posts(repo, limit=limit, offset=offset)
    enriched = await _enrich_posts(session, list(items), user.id)
    return PostList(items=enriched, limit=limit, offset=offset)

@router.get("/me", response_model=PostList)
async def list_my_posts(
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    limit = max(1, min(limit, 50))
    offset = max(0, offset)

    repo = SqlPostRepository(session)
    items = await usecases.list_my_posts(repo, author_id=user.id, limit=limit, offset=offset)
    enriched = await _enrich_posts(session, list(items), user.id)
    return PostList(items=enriched, limit=limit, offset=offset)

@router.get("/friends", response_model=PostList)
async def list_friends_posts(
    limit: int = 30,
    offset: int = 0,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    limit = max(1, min(limit, 50))
    offset = max(0, offset)

    friends_repo = SqlFriendRepository(session)
    friend_ids = await friends_repo.list_friend_ids(user.id)
    if not friend_ids:
        return PostList(items=[], limit=limit, offset=offset)

    res = await session.execute(
        select(Post)
        .where(Post.author_id.in_(friend_ids))
        .order_by(desc(Post.created_at))
        .limit(limit)
        .offset(offset)
    )
    rows = res.scalars().all()
    dtos = [
        PostDTO(
            id=p.id,
            author_id=p.author_id,
            text=p.text,
            media_path=p.media_path,
            original_post_id=p.original_post_id,
            created_at=p.created_at,
        )
        for p in rows
    ]
    enriched = await _enrich_posts(session, dtos, user.id)
    return PostList(items=enriched, limit=limit, offset=offset)

@router.post("", response_model=PostCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    text: str = Form(""),
    original_post_id: int | None = Form(None),
    file: UploadFile | None = File(None),
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):

    # Validate repost original id if provided
    if original_post_id is not None:
        original = await session.get(Post, original_post_id)
        if original is None:
            raise HTTPException(status_code=404, detail="Original post not found")

    MEDIA_DIR.mkdir(parents=True, exist_ok=True)

    filename: str | None = None
    if file is not None:
        allowed = {"image/png", "image/jpeg", "image/webp", "image/gif"}
        if file.content_type not in allowed:
            raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

        ext = Path(file.filename or "").suffix.lower()[:10] or ".bin"
        filename = f"{uuid.uuid4().hex}{ext}"
        out_path = MEDIA_DIR / filename

        data = await file.read()
        if len(data) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File too large (max 10MB)")
        out_path.write_bytes(data)

    repo = SqlPostRepository(session)
    dto = await usecases.create_post(
        repo,
        author_id=user.id,
        text=text,
        media_path=filename,
        original_post_id=original_post_id,
    )

    created = PostRead(
        id=dto.id,
        author_id=dto.author_id,
        text=dto.text,
        media_url=to_media_url(dto.media_path),
        original_post_id=dto.original_post_id,
        original_post=None,
        like_count=0,
        comment_count=0,
        liked_by_me=False,
        created_at=dto.created_at,
    )

    if dto.original_post_id:
        res = await session.execute(select(Post).where(Post.id == dto.original_post_id))
        orig = res.scalar_one_or_none()
        created.original_post = _map_original(orig)

    return PostCreateResponse(post=created)


@router.patch("/{post_id}", response_model=PostCreateResponse)
async def update_post(
    post_id: int,
    text: str | None = Form(None),
    remove_media: bool = Form(False),
    file: UploadFile | None = File(None),
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    res = await session.execute(select(Post).where(Post.id == post_id))
    post = res.scalar_one_or_none()
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    if (post.author_id != user.id) and (not user.is_superuser):
        raise HTTPException(status_code=403, detail="Not allowed")

    old_media = post.media_path

    # update text
    if text is not None:
        post.text = text

    # file handling
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    if file is not None:
        allowed = {"image/png", "image/jpeg", "image/webp", "image/gif"}
        if file.content_type not in allowed:
            raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

        data = await file.read()
        if len(data) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File too large (max 10MB)")

        ext = Path(file.filename or "").suffix.lower()[:10] or ".bin"
        filename = f"{uuid.uuid4().hex}{ext}"
        out_path = MEDIA_DIR / filename
        out_path.write_bytes(data)
        post.media_path = filename
        remove_media = False  # replaced
    elif remove_media:
        post.media_path = None

    await session.commit()
    await session.refresh(post)

    # cleanup old file if needed
    if old_media and (old_media != post.media_path) and (remove_media or file is not None):
        try:
            fp = MEDIA_DIR / old_media
            if fp.exists():
                fp.unlink()
        except Exception:
            pass

    dto = PostDTO(
        id=post.id,
        author_id=post.author_id,
        text=post.text,
        media_path=post.media_path,
        original_post_id=post.original_post_id,
        created_at=post.created_at,
    )
    enriched = await _enrich_posts(session, [dto], user.id)
    return PostCreateResponse(post=enriched[0])

@router.delete("/{post_id}")
async def delete_post(
    post_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    # fetch media_path first so we can delete the file after DB deletion
    res = await session.execute(select(Post).where(Post.id == post_id))
    p = res.scalar_one_or_none()
    media_path = p.media_path if p else None

    repo = SqlPostRepository(session)
    try:
        await usecases.delete_post(repo, post_id=post_id, requester_id=user.id, is_admin=user.is_superuser)
    except PermissionError:
        raise HTTPException(status_code=403, detail="Not allowed")

    # best-effort media cleanup
    if media_path:
        try:
            fp = MEDIA_DIR / media_path
            if fp.exists():
                fp.unlink()
        except Exception:
            pass

    return {"status": "ok"}

# --- Likes ---
# --- Likes ---
@router.post("/{post_id}/like")
async def like_post(
    post_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlInteractionsRepository(session)
    await repo.like(post_id, user.id)
    return {"status": "ok"}

@router.delete("/{post_id}/like")
async def unlike_post(
    post_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlInteractionsRepository(session)
    await repo.unlike(post_id, user.id)
    return {"status": "ok"}

# --- Comments ---
@router.get("/{post_id}/comments", response_model=CommentList)
async def list_comments(
    post_id: int,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    repo = SqlInteractionsRepository(session)
    items = await repo.list_comments(post_id, limit, offset)
    # Return oldest->newest
    items = list(reversed(items))
    return CommentList(
        items=[
            CommentRead(
                id=c.id,
                post_id=c.post_id,
                author_id=c.author_id,
                text=c.text,
                parent_comment_id=c.parent_comment_id,
                created_at=c.created_at,
            )
            for c in items
        ],
        limit=limit,
        offset=offset,
    )

@router.post("/{post_id}/comments")
async def add_comment(
    post_id: int,
    text: str,
    parent_comment_id: int | None = None,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlInteractionsRepository(session)
    c = await repo.add_comment(post_id, user.id, text=text, parent_comment_id=parent_comment_id)
    return {"status": "ok", "comment_id": c.id}

@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlInteractionsRepository(session)
    try:
        await repo.delete_comment(comment_id, requester_id=user.id, is_admin=user.is_superuser)
        return {"status": "ok"}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Not allowed")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
