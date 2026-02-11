import uuid
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class ReportDTO:
    id: int
    reporter_id: uuid.UUID
    post_id: int
    reason: str
    status: str
    created_at: datetime
