import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.database import get_async_session
from app.domains.identity.dependencies import current_active_user
from app.domains.moderation.schemas import (
    ReportCreateResponse,
    PostReportRead,
    PostReportsResponse,
    PostModerationRead,
)
from app.domains.socialgraph.schemas import UserBrief
from app.infra.db.models.content import Post, Report
from app.infra.db.models.identity import Profile, User
from app.infra.repositories.moderation_repo import SqlModerationRepository

router = APIRouter(prefix="/moderation", tags=["moderation"])

MEDIA_DIR = Path(os.getenv("MEDIA_DIR", "/app/media"))

def to_media_url(media_path: str | None) -> str | None:
    if not media_path:
        return None
    return f"/media/{media_path}"

def require_admin(user: User):
    if not user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin only")


@router.post("/posts/{post_id}/report", response_model=ReportCreateResponse, status_code=status.HTTP_201_CREATED)
async def report_post(
    post_id: int,
    reason: str | None = None,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlModerationRepository(session)
    try:
        r = await repo.report_post(post_id, reporter_id=user.id)
        # best-effort save reason if provided
        if reason is not None and hasattr(r, "reason"):
            r.reason = reason
            await session.commit()
        return ReportCreateResponse(status="ok")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/reports/posts", response_model=PostReportsResponse)
async def list_open_post_reports(
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    require_admin(user)
    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    # Join report -> post, plus reporter/author profiles
    ReporterUser = aliased(User)
    AuthorUser = aliased(User)
    ReporterProfile = aliased(Profile)
    AuthorProfile = aliased(Profile)

    stmt = (
        select(Report, Post, ReporterUser, ReporterProfile, AuthorUser, AuthorProfile)
        .join(Post, Report.post_id == Post.id)
        .join(ReporterUser, Report.reporter_id == ReporterUser.id)
        .outerjoin(ReporterProfile, ReporterProfile.user_id == ReporterUser.id)
        .join(AuthorUser, Post.author_id == AuthorUser.id)
        .outerjoin(AuthorProfile, AuthorProfile.user_id == AuthorUser.id)
        .where(Report.status == "open")
        .order_by(desc(Report.created_at))
        .limit(limit)
        .offset(offset)
    )
    res = await session.execute(stmt)

    items: list[PostReportRead] = []
    for r, p, ru, rp, au, ap in res.all():
        reporter = UserBrief(
            id=ru.id,
            email=ru.email,
            nickname=(rp.nickname if rp else (ru.email.split("@")[0] if ru.email else "user")),
            avatar_url=(rp.avatar_url if rp else None),
        )
        author = UserBrief(
            id=au.id,
            email=au.email,
            nickname=(ap.nickname if ap else (au.email.split("@")[0] if au.email else "user")),
            avatar_url=(ap.avatar_url if ap else None),
        )
        post = PostModerationRead(
            id=p.id,
            text=p.text,
            media_url=to_media_url(p.media_path),
            created_at=p.created_at,
            author=author,
        )
        items.append(
            PostReportRead(
                id=r.id,
                status=r.status,
                created_at=r.created_at,
                reason=getattr(r, "reason", "") or "",
                reporter=reporter,
                post=post,
            )
        )

    return PostReportsResponse(items=items, limit=limit, offset=offset)


@router.post("/reports/posts/{report_id}/resolve")
async def resolve_post_report(
    report_id: int,
    action: str,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    require_admin(user)
    repo = SqlModerationRepository(session)
    try:
        media_path = await repo.resolve_report(report_id, action=action)

        # If post was deleted, also remove file (best-effort)
        if action.strip().lower() == "delete" and media_path:
            try:
                fp = (MEDIA_DIR / media_path)
                if fp.exists():
                    fp.unlink()
            except Exception:
                pass

        return {"status": "ok"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
