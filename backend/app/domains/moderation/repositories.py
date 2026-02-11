from __future__ import annotations
from typing import Protocol, Sequence
from app.domains.moderation.types import ReportDTO

class ModerationRepository(Protocol):
    async def list_open_reports(self, limit: int, offset: int) -> Sequence[ReportDTO]: ...
    async def resolve_report(self, report_id: int) -> None: ...
