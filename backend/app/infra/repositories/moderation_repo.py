from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.content import Report, Post


class SqlModerationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def report_post(self, post_id: int, reporter_id, reason: str | None = None):
        """
        Idempotent behavior:
        - If (reporter_id, post_id) report already exists (open OR resolved), update reason and reopen.
        - This avoids UNIQUE constraint errors and makes the UI safe for double-click.
        """

        # Check any existing report (unique constraint is on reporter_id + post_id)
        res = await self.session.execute(
            select(Report).where(
                Report.post_id == post_id,
                Report.reporter_id == reporter_id,
            )
        )
        existing = res.scalar_one_or_none()
        if existing is not None:
            if reason is not None:
                existing.reason = reason
            if existing.status != "open":
                existing.status = "open"
                # move it up in admin list (best effort)
                try:
                    existing.created_at = datetime.utcnow()
                except Exception:
                    pass
            await self.session.commit()
            await self.session.refresh(existing)
            return existing

        r = Report(post_id=post_id, reporter_id=reporter_id, reason=reason or "", status="open")
        self.session.add(r)
        try:
            await self.session.commit()
        except IntegrityError:
            # Race / double-click: someone already inserted same unique key
            await self.session.rollback()
            res = await self.session.execute(
                select(Report).where(
                    Report.post_id == post_id,
                    Report.reporter_id == reporter_id,
                )
            )
            existing = res.scalar_one_or_none()
            if existing is None:
                raise
            if reason is not None:
                existing.reason = reason
            if existing.status != "open":
                existing.status = "open"
                try:
                    existing.created_at = datetime.utcnow()
                except Exception:
                    pass
            await self.session.commit()
            await self.session.refresh(existing)
            return existing

        await self.session.refresh(r)
        return r

    async def list_open_reports(self, limit: int = 50, offset: int = 0):
        stmt = (
            select(Report)
            .where(Report.status == "open")
            .order_by(desc(Report.created_at))
            .limit(limit)
            .offset(offset)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def resolve_report(self, report_id: int, action: str):
        action = (action or "").strip().lower()
        if action not in ("dismiss", "delete"):
            raise ValueError("Invalid action")

        res = await self.session.execute(select(Report).where(Report.id == report_id))
        r = res.scalar_one_or_none()
        if r is None:
            raise ValueError("Report not found")
        if r.status != "open":
            raise ValueError("Report already resolved")

        media_path = None

        if action == "dismiss":
            r.status = "resolved"
            if hasattr(r, "action"):
                setattr(r, "action", action)
            await self.session.commit()
            return None

        # action == "delete"
        post = await self.session.get(Post, r.post_id)
        if post is not None:
            media_path = post.media_path
            await self.session.delete(post)

        # Safety: delete all reports for this post so we don't leave orphans in SQLite
        await self.session.execute(Report.__table__.delete().where(Report.post_id == r.post_id))

        await self.session.commit()
        return media_path
